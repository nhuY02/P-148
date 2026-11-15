"""Shared finance drafts, explicit simulations and confirmed lead creation."""
import json
import re
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlencode
from uuid import NAMESPACE_URL, uuid5

from pydantic import BaseModel, ConfigDict, Field

from app.tools import catalog
from app.tools.installment_calculator import calculate_installment
from app.input_validation import LIMITS, input_warnings


@dataclass
class FinanceActor:
    user_id: str
    session_factory: object


finance_actor: ContextVar[FinanceActor | None] = ContextVar("finance_actor", default=None)
# None is CLI; an empty action marks an ordinary web turn.
finance_ui_action: ContextVar[str | None] = ContextVar("finance_ui_action", default=None)
FINANCE_RETRY_PROMPT = "Hãy xử lý lại thông tin tôi vừa cung cấp trong lượt chưa thành công, cập nhật vào bản nháp đã có và hỏi tiếp phần còn thiếu. Chưa gửi yêu cầu."


def customer_income(old, message):
    """Read a self-reported income, including a short answer to an income question.

    Only customer text supplies the number, never a model's tool arguments.
    """
    amount = r"(?P<number>\d+(?:[.,]\d+)*)\s*(?P<unit>trieu|tr|cu|vnd|dong)\b"
    explicit = re.compile(r"\b(?:thu nhap|luong)\s+(?:\w+\s+){0,8}?" + amount)
    short = re.compile(r"(?:(?:tam|khoang|la)\s+)?" + amount + r"(?:\s*(?:nhe|nha|em|chi|a|moi thang|/thang))*[.!?]*")
    awaiting, found = False, None
    for turn in [*old.history, {"role": "user", "content": message}]:
        text = catalog.plain(turn.get("content", "")).strip()
        if turn.get("role") == "assistant":
            awaiting = "thu nhap" in text and bool(re.search(r"bao nhieu|cho.*biet|xin.*thu nhap", text))
        elif turn.get("role") == "user":
            if re.search(r"\b(?:thu nhap|luong)\b", text) and re.search(r"\b(?:khong phai|khong khai|chua co|khong co)\b", text):
                found, awaiting = None, False
                continue
            match = explicit.search(text) or (short.fullmatch(text) if awaiting else None)
            awaiting = False
            if match:
                token = match["number"]
                normalized = re.sub(r"[.,]", "", token) if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", token) else token.replace(",", ".")
                value = float(normalized) * (1_000_000 if match["unit"] in {"trieu", "tr", "cu"} else 1)
                if 0 < value < float("inf"):
                    found = {"value": value, "source": "customer", "text": turn["content"]}
    return found


class FinanceOptionsInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)
    kind: Literal["installment", "deposit"] = "installment"
    model_name: str | None = Field(None, min_length=1, max_length=200)
    down_payment_vnd: float | None = Field(None, ge=0, le=LIMITS["vehicle_price_max"])
    months: int | None = Field(None, ge=LIMITS["months_min"], le=LIMITS["months_max"])
    annual_interest_rate_percent: float | None = Field(None, ge=0, le=LIMITS["annual_rate_max"],
        description="Explicit simulation assumption chosen by the customer, not a lender policy. Never assume zero.")
    deposit_amount_vnd: float | None = Field(None, gt=0, le=LIMITS["vehicle_price_max"])
    customer_name: str | None = Field(None, min_length=2, max_length=255)
    customer_phone: str | None = Field(None, min_length=9, max_length=50)
    occupation: str | None = Field(None, min_length=1, max_length=200)
    monthly_income_vnd: float | None = Field(None, gt=0, le=LIMITS["income_max"])
    interaction_mode: Literal["choose", "assisted"] | None = Field(None,
        description="Use assisted when the customer asks AI to help prepare the request; keep that choice across turns.")


def simulation_constraints():
    fields = FinanceOptionsInput.model_json_schema()["properties"]
    return {key: {bound: fields[key]["anyOf"][0][bound] for bound in ("minimum", "maximum")}
            for key in ("months", "annual_interest_rate_percent")}


def finance_inputs_complete(draft, contact):
    required = ["vehicle_id", "customer_name", "customer_phone"]
    if draft.get("kind", "installment") == "installment":
        required += ["down_payment_vnd", "months", "annual_interest_rate_percent", "occupation", "monthly_income_vnd"]
    else:
        required += ["deposit_amount_vnd"]
    values = {**draft, **contact}
    return all(values.get(key) is not None and values.get(key) != "" for key in required)


def missing_finance_question(draft, contact):
    """Ask one missing input without fabricating an offer or customer data."""
    if not draft.get("vehicle_id"):
        return "Chị muốn lập yêu cầu cho mẫu xe nào?"
    if draft.get("kind", "installment") == "installment":
        for field, question in (
            ("down_payment_vnd", "Chị dự kiến trả trước bao nhiêu tiền?"),
            ("months", "Chị muốn chọn kỳ hạn bao nhiêu tháng để mô phỏng?"),
            ("annual_interest_rate_percent", "Chị muốn dùng lãi suất giả định bao nhiêu phần trăm mỗi năm để tính thử? Đây là giả định mô phỏng, chưa phải lãi suất được duyệt."),
        ):
            if draft.get(field) is None:
                return question
    elif draft.get("deposit_amount_vnd") is None:
        return "Chị muốn đề xuất đặt cọc bao nhiêu tiền?"
    for field, question in (
        ("customer_name", "Chị cho em xin họ tên để chuẩn bị yêu cầu nhé?"),
        ("customer_phone", "Chị muốn nhân viên liên hệ qua số điện thoại nào?"),
    ):
        if not contact.get(field):
            return question
    if draft.get("kind", "installment") == "installment":
        if not contact.get("occupation"):
            return "Công việc hoặc nghề nghiệp hiện tại của chị là gì?"
        if not contact.get("monthly_income_vnd"):
            return "Thu nhập hàng tháng chị muốn khai trong yêu cầu là bao nhiêu?"
    return "Thông tin bản nháp vẫn được giữ. Chị chọn thử lại để em chuẩn bị bản tóm tắt cho chị kiểm tra; chưa gửi yêu cầu."


class FinanceRequestInput(FinanceOptionsInput):
    model_name: str = Field(min_length=1, max_length=200)
    customer_name: str = Field(min_length=2, max_length=255)
    customer_phone: str = Field(min_length=9, max_length=50)
    occupation: str | None = Field(None, min_length=1, max_length=200)
    monthly_income_vnd: float | None = Field(None, gt=0, le=LIMITS["income_max"])
    preferred_branch_id: str | None = Field(None, max_length=100)


def prepare_options(**args):
    query = FinanceOptionsInput.model_validate(args)
    contact_fields = {"customer_name", "customer_phone", "occupation", "monthly_income_vnd"}
    contact = query.model_dump(include=contact_fields, exclude_none=True)
    if contact.get("customer_phone"):
        from app.api.leads_routes import validate_vietnamese_phone
        contact["customer_phone"] = validate_vietnamese_phone(contact["customer_phone"])
    draft = query.model_dump(exclude=contact_fields | {"interaction_mode"}, exclude_none=True)
    result = {"status": "ok", "finance_draft": draft,
              "customer_details": contact,
              "message": "Offer self-service form or AI-assisted preparation. No order created. Missing policy does not prevent simulation with customer-selected assumptions."}
    result["simulation_input_constraints"] = simulation_constraints()
    if query.model_name:
        vehicle = catalog.get_vehicle(query.model_name)
        if vehicle.get("status") != "ok":
            return vehicle
        draft.update(model_name=vehicle["vehicle"]["name"],
                     vehicle_id=vehicle["source"]["id"], vehicle_price_vnd=vehicle["vehicle"]["price_vnd"])
        result["source"] = vehicle["source"]
        result["vehicle"] = {k: v for k, v in vehicle["vehicle"].items() if k != "raw"}
        price = draft["vehicle_price_vnd"]
        if query.kind == "deposit" and query.deposit_amount_vnd is not None:
            if not price or query.deposit_amount_vnd > price:
                raise ValueError("Tiền đặt cọc không được vượt giá xe được ghi trong danh mục; nếu chưa có giá, hãy yêu cầu nhân viên tư vấn.")
        if price and query.down_payment_vnd is not None and query.down_payment_vnd >= price:
            raise ValueError("Down payment must be less than catalog price")
        if query.kind == "installment" and price and all(value is not None for value in (
                query.down_payment_vnd, query.months, query.annual_interest_rate_percent)):
            result["simulation"] = calculate_installment(vehicle_price_vnd=price,
                down_payment_vnd=query.down_payment_vnd, months=query.months,
                annual_interest_rate_percent=query.annual_interest_rate_percent)
            result["sources"] = [{"file": "app/tools/installment_calculator.py",
                                  "record_id": "explicit-assumption-simulation", "field": "formula"}]
    result["warnings"] = input_warnings(income=query.monthly_income_vnd)
    return result


def request_preview(args):
    """Validate a complete proposal without writing or claiming lender approval."""
    from app.api.leads_routes import validate_branch, validate_vietnamese_phone

    query = FinanceRequestInput.model_validate(args)
    phone = validate_vietnamese_phone(query.customer_phone)
    validate_branch(query.preferred_branch_id)
    options = prepare_options(**query.model_dump(include=set(FinanceOptionsInput.model_fields), exclude_none=True))
    if options["status"] != "ok":
        raise ValueError("Choose a known, unambiguous catalog model")
    if query.kind == "installment" and (not options.get("simulation") or not query.occupation or query.monthly_income_vnd is None):
        raise ValueError("Need down payment, term, customer-chosen assumed rate, occupation and self-reported income")
    if query.kind == "deposit" and query.deposit_amount_vnd is None:
        raise ValueError("Need proposed deposit amount")
    return query.model_copy(update={"customer_phone": phone}), options


def draft_key(session_id, draft):
    content = {k: v for k, v in draft.items() if k != "request_key"}
    return str(uuid5(NAMESPACE_URL, session_id + json.dumps(content, ensure_ascii=False, sort_keys=True)))


def confirmation_text(pending):
    query = FinanceRequestInput.model_validate(pending["arguments"])
    options = pending.get("options")
    if options is None:
        _, options = request_preview(pending["arguments"])
    draft = options["finance_draft"]
    lines = ["Anh/chị kiểm tra yêu cầu trước khi gửi:",
             f"- Loại: {'trả góp' if query.kind == 'installment' else 'đề xuất đặt cọc'}; xe: {draft['model_name']}.",
             f"- Khách hàng: {query.customer_name}; điện thoại: {query.customer_phone}."]
    if query.kind == "installment":
        lines += [f"- Giá tham khảo trong danh mục xe: {draft['vehicle_price_vnd']:,.0f} VND; trả trước: {query.down_payment_vnd:,.0f} VND.",
                  f"- Kỳ hạn mong muốn: {query.months} tháng; lãi suất giả định: {query.annual_interest_rate_percent:g}%/năm.",
                  f"- Góp mỗi tháng ước tính: {options['simulation']['monthly_payment_vnd']:,.0f} VND; chưa gồm phí/bảo hiểm.",
                  f"- Nghề nghiệp: {query.occupation}; thu nhập tháng tự khai: {query.monthly_income_vnd:,.0f} VND."]
    else:
        lines += [f"- Tiền đặt cọc đề xuất: {query.deposit_amount_vnd:,.0f} VND; chưa thu tiền."]
    if query.preferred_branch_id:
        lines.append(f"- Điểm bán: {query.preferred_branch_id}.")
    lines.extend(f"- Lưu ý: {warning}" for warning in input_warnings(income=query.monthly_income_vnd))
    lines += ["Chưa tạo đơn. Xác nhận đồng ý chuyển các thông tin trên cho nhân viên xem xét; đây chưa phải phê duyệt tín dụng hoặc xác nhận giao dịch.",
              "Trả lời “xác nhận” để gửi yêu cầu, hoặc “hủy”."]
    return "\n".join(lines)


async def submit_request(pending):
    from app.api.leads_routes import LeadCreateBody, create_lead_record
    from app.persistence import UserRow

    actor = finance_actor.get()
    if actor is None:
        return {"status": "authentication_required", "message": "Đăng nhập trên website để gửi đơn. CLI chỉ hỗ trợ tư vấn/mô phỏng, chưa gửi đơn."}
    query, options = request_preview(pending["arguments"])
    if pending.get("options") and any(options.get(key) != pending["options"].get(key)
                                      for key in ("finance_draft", "simulation")):
        return {"status": "stale_quote", "message": "Giá tham khảo trong danh mục xe hoặc kết quả ước tính đã thay đổi so với bản anh/chị đã xem. Hãy hủy bản cũ và lập lại để kiểm tra trước khi gửi."}
    draft = options["finance_draft"]
    summary = confirmation_text(pending).split("Chưa tạo đơn.")[0] + "Khách đã xác nhận gửi thông tin cho nhân viên xem xét; chưa phê duyệt tín dụng/chưa thu tiền."
    body = LeadCreateBody(kind=query.kind, vehicle_id=draft["vehicle_id"],
        customer_name=query.customer_name, customer_phone=query.customer_phone,
        preferred_branch_id=query.preferred_branch_id,
        amount_vnd=query.down_payment_vnd if query.kind == "installment" else query.deposit_amount_vnd,
        months=query.months if query.kind == "installment" else None,
        estimated_monthly_payment_vnd=options.get("simulation", {}).get("monthly_payment_vnd"),
        monthly_income_vnd=query.monthly_income_vnd,
        conversation_summary=summary[:2000], request_key=pending["request_key"])
    with actor.session_factory() as db:
        user = db.get(UserRow, actor.user_id)
        if not user or not user.is_active or user.role != "customer":
            return {"status": "authentication_required", "message": "Đăng nhập bằng tài khoản khách hàng để gửi yêu cầu."}
        lead = await create_lead_record(body, user, db)
    return {"status": "success", "lead": lead}


def actions_for(draft):
    params = {"kind": draft.get("kind", "installment")}
    mapping = {"vehicle_id": "vehicle", "vehicle_price_vnd": "price", "down_payment_vnd": "down",
               "months": "months", "annual_interest_rate_percent": "rate", "deposit_amount_vnd": "deposit",
               "request_key": "requestKey"}
    params.update({target: draft[key] for key, target in mapping.items() if draft.get(key) is not None})
    kind_label = "trả góp" if params["kind"] == "installment" else "đặt cọc"
    return [
        {"action_id": "finance-self", "label": "Tự điền và gửi yêu cầu", "action_type": "open_url",
         "href": "/installment?" + urlencode(params)},
        {"action_id": "finance-assisted", "label": "Nhờ AI lập yêu cầu", "action_type": "send_message",
         "prompt": f"Tôi muốn nhờ AI hỗ trợ lập yêu cầu {kind_label} theo thông tin đã có. Hãy hỏi phần còn thiếu và cho tôi kiểm tra trước khi gửi."},
    ]


def action_reply(executor):
    if executor.finance_error:
        return executor.finance_error + " Chưa xác nhận gửi đơn thành công; thông tin vẫn được giữ để thử lại."
    if executor.lead:
        lead = executor.lead
        return f"Đã ghi nhận yêu cầu {lead['lead_id']} ở trạng thái chờ nhân viên xem xét. Đây chưa phải phê duyệt tín dụng hoặc xác nhận thu tiền."
    if executor.pending and executor.pending.get("tool_name") == "create_finance_request":
        return confirmation_text(executor.pending)
    return None


def finance_actions(executor):
    if executor.lead:
        return [{"action_id": "finance-history", "label": "Xem yêu cầu đã gửi", "action_type": "open_url", "href": "/history"}]
    if executor.pending:
        if executor.pending.get("tool_name") == "create_finance_request":
            return [{"action_id": "finance-confirm", "label": "Gửi yêu cầu cho nhân viên", "action_type": "send_message", "prompt": "xác nhận"},
                    {"action_id": "finance-cancel", "label": "Hủy yêu cầu", "action_type": "send_message", "prompt": "hủy"}]
        return []
    if executor.finance_mode == "assisted":
        if executor.finance_retry:
            return [{"action_id": "finance-retry", "label": "Thử lại bước này", "action_type": "send_message",
                     "prompt": FINANCE_RETRY_PROMPT}]
        return []
    return actions_for(executor.finance_draft) if executor.finance_draft else []
