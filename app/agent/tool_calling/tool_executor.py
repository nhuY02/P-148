"""Validate and execute proposals; model output never supplies server identity."""
import asyncio
import hashlib
import json
import logging
import re
import time
from uuid import NAMESPACE_URL, uuid5

from pydantic import ValidationError
from fastapi import HTTPException

from app.tools.catalog import plain
from .energy_comparison import grounded_arguments, merge_draft
from .finance import FinanceOptionsInput, FinanceRequestInput, draft_key, request_preview, submit_request, finance_ui_action, actions_for, customer_income, finance_inputs_complete, FINANCE_RETRY_PROMPT
from .temporal import annotate_periods
from .resilience import audit
from app.observability import traced

logger = logging.getLogger(__name__)


class ToolExecutor:
    def __init__(self, registry, settings, old, message):
        self.registry, self.settings, self.old = registry, settings, old
        self.message = message
        self.pending = old.native_memory.get("pending_action")
        self.confirmed = plain(message).strip().rstrip(".! ") in {
            "dong y", "xac nhan", "vang", "da", "ok", "yes", "confirm",
        }
        self.cancelled = plain(message).strip().rstrip(".! ") in {"huy", "khong", "cancel", "no"}
        if self.cancelled:
            self.pending = None
        self.cache = {}
        self.invocations = []
        self.ticket = None
        self.lead = None
        self.finance_error = None
        self.finance_draft = dict(old.native_memory.get("finance_draft") or {})
        self.finance_contact = dict(old.native_memory.get("finance_contact") or {})
        self.finance_mode = old.native_memory.get("finance_mode")
        self.finance_retry = False
        self.energy_draft = dict(old.native_memory.get("energy_draft") or {})
        self.energy_result = None
        action = finance_ui_action.get()
        if action == "finance-assisted" or (action is not None and self.finance_draft and
                message == actions_for(self.finance_draft)[1]["prompt"]):
            self.finance_mode = "assisted"
        self.income_criterion = customer_income(old, message)
        self.contact_updated = False
        if action is not None and self.finance_mode == "assisted" and not self.pending and not self.cancelled:
            if (self.income_criterion and (self.income_criterion["text"] == message or action == "finance-retry" or message.strip() == FINANCE_RETRY_PROMPT)
                    and self.finance_contact.get("monthly_income_vnd") != self.income_criterion["value"]):
                self.finance_contact["monthly_income_vnd"] = self.income_criterion["value"]
                self.contact_updated = True

    def _contact_arguments(self, raw):
        """Server-owned contact survives redacted history and model rephrasing."""
        from app.api.leads_routes import validate_vietnamese_phone
        raw = {key: value for key, value in raw.items() if value is not None}
        candidates = re.findall(r"(?<!\d)(?:\+?84|0)(?:[\s().-]*\d){8,10}(?!\d)", self.message)
        phone = None
        for candidate in candidates:
            try:
                phone = validate_vietnamese_phone(candidate)
            except HTTPException:
                continue
        if candidates and phone is None:
            raise HTTPException(422, "Số điện thoại mới chưa hợp lệ; số đã lưu vẫn được giữ.")
        if phone:
            raw["customer_phone"] = phone
        elif self.finance_contact.get("customer_phone"):
            raw["customer_phone"] = self.finance_contact["customer_phone"]
        if self.income_criterion:
            raw["monthly_income_vnd"] = self.income_criterion["value"]
        return raw

    async def prepare_complete_finance(self):
        if (finance_ui_action.get() is None or self.finance_mode != "assisted" or self.pending or self.lead or self.cancelled
                or not finance_inputs_complete(self.finance_draft, self.finance_contact)):
            return False
        args = {k: v for k, v in {**self.finance_draft, **self.finance_contact}.items()
                if k in FinanceRequestInput.model_fields}
        result = await self.execute({"id": "server-finance-preview", "function": {
            "name": "create_finance_request", "arguments": json.dumps(args)}}, remaining=self.settings.agent_tool_timeout)
        return result["status"] == "needs_confirmation"

    async def _finance_action(self, args):
        if self.cancelled or self.lead:
            return {"status": "blocked", "message": "Yêu cầu đã hủy hoặc đã được gửi."}
        proposed = {"tool_name": "create_finance_request", "arguments": args}
        if self.pending and any(self.pending.get(key) != value for key, value in proposed.items()):
            return {"status": "blocked", "message": "Hủy yêu cầu đang chờ trước khi thay đổi thông tin."}
        query, options = request_preview(args)
        self.finance_contact.update(options.get("customer_details", {}))
        draft = options["finance_draft"]
        request_key = draft_key(self.old.session_id, draft)
        # Same financial draft -> same key in the form and AI submission.
        if all(self.finance_draft.get(k) == v for k, v in draft.items()):
            request_key = self.finance_draft.get("request_key") or request_key
        self.finance_draft = {**draft, "request_key": request_key}
        if self.confirmed and self.pending:
            try:
                result = await submit_request(self.pending)
            except Exception:
                self.finance_error = "Chưa thể xác nhận lưu yêu cầu lúc này. Anh/chị có thể thử xác nhận lại; hệ thống giữ mã yêu cầu để tránh tạo trùng."
                return {"status": "unavailable", "message": self.finance_error}
            if result["status"] == "success":
                self.lead, self.pending = result["lead"], None
            else:
                self.finance_error = result["message"]
            return result
        self.pending = {**proposed, "request_key": request_key, "options": options}
        return {"status": "needs_confirmation", "verified_context": options,
                "message": "Chưa tạo đơn. Server sẽ hiển thị bản tóm tắt để khách xác nhận."}

    def _action(self, name, args):
        if self.cancelled:
            return {"status": "blocked", "error": "action_cancelled"}
        if self.ticket:
            return {"status": "blocked", "error": "action_already_executed"}
        proposed = {"tool_name": name, "arguments": args}
        if self.confirmed and self.pending and all(
            self.pending.get(key) == val for key, val in proposed.items()
        ):
            # Stable identity persisted with the turn. Retried confirmations or
            # process restarts produce the same ticket, not an additional write.
            from app.graph import QUEUE

            ticket_id = self.pending["ticket_id"]
            self.ticket = next((item for item in QUEUE.items if item["id"] == ticket_id), None)
            if self.ticket is None:
                self.ticket = {
                    "id": ticket_id, "session_id": self.old.session_id,
                    "intent": self.registry[name].intent,
                    "reason": "complaint" if name == "create_complaint_ticket" else "customer_confirmed",
                    "summary": args["summary"], "model": args.get("model"), "status": "pending",
                }
                QUEUE.items.append(self.ticket)
            self.pending = None
            return {"status": "success", "ticket_id": ticket_id,
                    "message": "Đã ghi nhận yêu cầu chuyển nhân viên; chưa xác nhận giao dịch."}
        if self.pending and any(self.pending.get(key) != val for key, val in proposed.items()):
            return {"status": "blocked", "error": "pending_action_mismatch",
                    "message": "Cần xác nhận hoặc hủy yêu cầu đang chờ trước."}
        key = json.dumps([self.old.session_id, self.old.total_model_calls, proposed], sort_keys=True)
        self.pending = {**proposed, "ticket_id": str(uuid5(NAMESPACE_URL, key))}
        return {"status": "needs_confirmation", "proposed_action": proposed,
                "message": "Chưa tạo yêu cầu. Hỏi người dùng xác nhận chuyển nội dung này đến nhân viên."}

    @traced("advisor.tool", kind="tool")
    async def execute(self, call, *, remaining):
        started = time.perf_counter()
        name = call["function"]["name"]
        record = {"tool_call_id": call["id"], "tool_name": name}
        self.invocations.append(record)
        error_type = None
        try:
            if len(self.invocations) > self.settings.max_tool_steps:
                output = {"status": "blocked", "error": "max_tool_steps"}
            elif remaining <= 0:
                output = {"status": "blocked", "error": "turn_deadline"}
            elif name not in self.registry:
                output = {"status": "blocked", "error": "tool_not_allowlisted"}
            else:
                spec = self.registry[name]
                raw = json.loads(call["function"]["arguments"])
                if name == "compare_with_gasoline" and isinstance(raw, dict):
                    raw = merge_draft(self.energy_draft, grounded_arguments(raw, self.old, self.message))
                if name in {"prepare_finance_options", "create_finance_request"} and isinstance(raw, dict):
                    raw = self._contact_arguments(raw)
                if name == "create_finance_request" and isinstance(raw, dict):
                    raw = {**self.finance_contact, **raw}
                args = spec.schema.model_validate(raw).model_dump(exclude_none=True)
                if name == "prepare_finance_options" and finance_ui_action.get() is not None:
                    if args.get("interaction_mode") == "assisted":
                        self.finance_mode = "assisted"
                record["arguments"] = args
                key = name + json.dumps(args, sort_keys=True, ensure_ascii=False)
                if name == "create_finance_request":
                    output = await self._finance_action(args)
                elif spec.writes:
                    output = self._action(name, args)
                elif key in self.cache:
                    output = self.cache[key]
                    record["cached"] = True
                else:
                    if name == "prepare_finance_options":
                        previous = {k: v for k, v in self.finance_draft.items() if k in FinanceOptionsInput.model_fields}
                        if args.get("kind", "installment") != previous.get("kind", "installment"):
                            previous = {k: v for k, v in previous.items() if k == "model_name"}
                        args = {**previous, **self.finance_contact, **args}
                    data = await asyncio.wait_for(
                        asyncio.to_thread(spec.handler, **args),
                        timeout=min(remaining, self.settings.agent_tool_timeout),
                    )
                    if name == "prepare_finance_options" and data.get("status") == "ok":
                        draft = data["finance_draft"]
                        draft["request_key"] = draft_key(self.old.session_id, draft)
                        self.finance_draft = draft
                        self.finance_contact.update(data.get("customer_details", {}))
                    data = annotate_periods(data)
                    serialized = json.dumps(data, ensure_ascii=False, default=str)
                    if len(serialized) > self.settings.agent_output_chars:
                        output = {"status": "unavailable", "error": "output_too_large",
                                  "message": "Thu hẹp yêu cầu hoặc dùng tool tra một mẫu xe."}
                    else:
                        status = data.get("status", "success") if isinstance(data, dict) else "success"
                        output = {"status": status, "data": data}
                        if name == "compare_with_gasoline" and status in {"needs_input", "estimate"}:
                            self.energy_draft = data["energy_draft"]
                            self.energy_result = data
                    self.cache[key] = output
        except HTTPException as exc:
            error_type = type(exc).__name__
            output = {"status": "invalid_arguments", "message": str(exc.detail)}
        except (ValidationError, ValueError, TypeError) as exc:
            error_type = type(exc).__name__
            if name == "compare_with_gasoline":
                self.energy_result = {"status": "needs_input", "energy_draft": self.energy_draft,
                    "verified_context": {"source": {"file": "app/agent/tool_calling/energy_comparison.py", "record_id": "energy_comparison_scope"}},
                    "reply": "Đầu vào so sánh năng lượng chưa hợp lệ. Thông tin trước đó vẫn được giữ; chị kiểm tra lại quãng đường, mức tiêu hao và giá năng lượng, các giá trị này cần là số dương."}
                output = {"status": "needs_input", "data": self.energy_result}
            else:
                output = {"status": "invalid_arguments", "error": "invalid_tool_arguments",
                      "message": "Kiểm tra dữ liệu; yêu cầu trả góp cần xe, khoản trả trước, kỳ hạn, lãi suất giả định khách chọn, họ tên, điện thoại, nghề nghiệp và thu nhập. Đặt cọc cần xe, số tiền, họ tên, điện thoại. Không tự bổ sung dữ kiện."}
        except TimeoutError as exc:
            error_type = type(exc).__name__
            output = {"status": "unavailable", "error": "tool_timeout"}
        except Exception as exc:
            error_type = type(exc).__name__
            output = {"status": "unavailable", "error": "tool_failed"}
        record["result"] = output
        if "arguments" in record:
            output["execution_inputs"] = record["arguments"]
            output["inputs_provenance"] = "validated_model_proposal_not_product_evidence"
        record["duration_ms"] = round((time.perf_counter() - started) * 1000, 2)
        record["argument_fingerprint"] = hashlib.sha256(
            json.dumps(record.get("arguments", {}), sort_keys=True).encode()
        ).hexdigest()[:16]
        logger.info("native_tool_complete tool=%s call_id=%s status=%s duration_ms=%s fingerprint=%s",
                    name, call["id"], output["status"], record["duration_ms"], record["argument_fingerprint"])
        statuses = {"ok": "completed", "success": "completed", "estimate": "estimate",
                    "needs_input": "missing_customer_input", "needs_clarification": "model_or_configuration_unclear",
                    "not_found": "not_in_catalog", "not_configured": "source_not_configured",
                    "invalid_arguments": "invalid_arguments", "blocked": "blocked", "unavailable": "read_unavailable"}
        reason = output.get("error") if output.get("error") in {
            "tool_timeout", "tool_failed", "invalid_tool_arguments", "output_too_large",
            "max_tool_steps", "turn_deadline", "tool_not_allowlisted"} else statuses.get(output["status"], "other")
        audit("tool_complete", stage="tool", tool=name if name in self.registry else "unrecognized",
              call_sequence=len(self.invocations), reason=reason,
              status=output["status"] if output["status"] in statuses else "other",
              duration_ms=record["duration_ms"], error_type=error_type)
        return output
