"""Keep customer criteria, execution inputs and sourced product facts separate."""
import math
import re
from dataclasses import dataclass

from app.nlu.slots import extract_slots
from app.tools.catalog import plain
from app.verifier import verify
from .facts import factual_payload
from .finance import missing_finance_question, customer_income
from .temporal import mask_clock_values


@dataclass
class TurnEvidence:
    customer_criteria: dict
    tool_invocations: list
    finance_executor: object = None

    @classmethod
    def collect(cls, old, message, invocations):
        criteria = {}
        for text in [h["content"] for h in old.history if h.get("role") == "user"] + [message]:
            slots = extract_slots(text)
            if slots.budget_million is not None:
                criteria["budget_million"] = {"value": slots.budget_million, "source": "customer", "text": text}
            elif slots.amount_candidates:
                # Do not reuse an old purchase budget for a new, unresolved amount role.
                criteria.pop("budget_million", None)
            if slots.daily_km is not None:
                criteria["daily_km"] = {"value": slots.daily_km, "source": "customer", "text": text}
            payment = re.search(r"\btra truoc\s+(?:(?:khoang|tam|la)\s+)*(\d+(?:[.,]\d+)*)\s*(trieu|tr|cu|vnd|dong)\b", plain(text))
            if payment:
                token, unit = payment.groups()
                amount = float(token.replace(".", "").replace(",", "")) if token.count(".") + token.count(",") > 1 else float(token.replace(",", "."))
                criteria["down_payment_million"] = {"value": amount / 1_000_000 if unit in {"vnd", "dong"} else amount, "source": "customer", "text": text}
            term = re.search(r"\b(\d+)\s*thang\b", plain(text))
            if term:
                criteria["requested_months"] = {"value": float(term[1]), "source": "customer", "text": text}
        income = customer_income(old, message)
        if income:
            criteria["monthly_income_million"] = {**income, "value": income["value"] / 1_000_000}
        return cls(criteria, invocations)

    def product_facts(self):
        def clean(value):
            if isinstance(value, dict):
                return {key: clean(child) for key, child in value.items()
                        if key not in {"inputs", "inputs_used", "requested_budget_vnd", "finance_draft", "customer_details"}}
            if isinstance(value, list):
                return [clean(child) for child in value]
            return value
        return [clean(payload) for item in self.tool_invocations
                if (payload := factual_payload(item)) is not None]

    def check(self, draft):
        # Only tightly scoped customer-criterion phrases are exempted. Never
        # append customer numbers or validated tool arguments to product facts.
        text = mask_clock_values(plain(draft).replace("*", "").replace("`", ""))
        person = r"(?:(?:cua\s+)?(?:anh|chi|ban|em|toi|minh)\s+)?"
        modifiers = r"(?:(?:la|khoang|tam|toi da|duoi|den|chi|co|o muc)\s+)*"
        number = r"(?P<number>\d+(?:[.,]\d+)*)"
        money = re.compile(r"\bngan sach\s+" + person + modifiers + number
                           + r"\s*(?P<unit>trieu(?:\s+dong)?|tr|cu|vnd|dong)\b")
        distance = re.compile(r"\b(?:quang duong(?:\s+di)?|nhu cau(?:\s+di)?|ban di|anh di|chi di)\s+"
                              + modifiers + number + r"\s*km\s*(?:/\s*ngay|moi ngay|hang ngay)\b")

        def mask(match, field):
            criterion = self.customer_criteria.get(field)
            if not criterion:
                return match.group()
            token = match["number"]
            if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", token) or token.count(".") + token.count(",") > 1:
                value = float(token.replace(".", "").replace(",", ""))
            else:
                value = float(token.replace(",", "."))
            if field in {"budget_million", "down_payment_million", "monthly_income_million"} and match["unit"] in {"vnd", "dong"}:
                value /= 1_000_000
            if not math.isclose(value, criterion["value"], rel_tol=1e-9):
                return match.group()
            start, end = match.span("number")
            return match.group()[:start - match.start()] + "[customer criterion]" + match.group()[end - match.start():]

        text = money.sub(lambda match: mask(match, "budget_million"), text)
        payment = re.compile(r"\b(?:(?:anh|chi|ban|toi|minh)\s+(?:(?:muon|du kien|se)\s+)?tra truoc"
                             r"|khoan tra truoc(?:\s+cua)?\s+(?:anh|chi|ban|toi|minh))\s+" + modifiers + number
                             + r"\s*(?P<unit>trieu(?:\s+dong)?|tr|cu|vnd|dong)\b")
        text = payment.sub(lambda match: mask(match, "down_payment_million"), text)
        income = re.compile(r"\bthu nhap\s+(?:(?:hang thang|moi thang|thang|tu khai|cua|anh|chi|ban|toi|minh|la|khoang|tam)\s+)*"
                            + number + r"\s*(?P<unit>trieu(?:\s+dong)?|tr|cu|vnd|dong)\b")
        text = income.sub(lambda match: mask(match, "monthly_income_million"), text)
        term = re.compile(r"\bky han mong muon\s+" + person + modifiers + number + r"\s*thang\b")
        text = term.sub(lambda match: mask(match, "requested_months"), text)
        text = distance.sub(lambda match: mask(match, "daily_km"), text)
        # Coordinated criteria: "ngân sách 13 triệu và đi 15 km/ngày".
        # Require the already-validated customer budget phrase; a vehicle's
        # "tầm chạy 15 km" remains an independent product assertion.
        coordinated = re.compile(r"\[customer criterion\]\s*(?:trieu(?:\s+dong)?|tr|cu|vnd|dong)"
                                 r"\s+va\s+di\s+" + number + r"\s*km\s*(?:/\s*ngay|moi ngay|hang ngay)\b")
        text = coordinated.sub(lambda match: mask(match, "daily_km"), text)
        return verify(text, self.product_facts())

    def repair_instruction(self, failures):
        criteria = {field: item["value"] for field, item in self.customer_criteria.items()}
        return (
            "Sửa đúng phần không có bằng chứng, giữ thông tin đã xác minh. "
            "Ngân sách/quãng đường khách cung cấp chỉ được nhắc như tiêu chí của khách, "
            "không được chuyển thành giá hoặc thông số xe. Viết rõ 'ngân sách ... triệu' "
            "hoặc 'quãng đường ... km/ngày'. Giá/thông số phải lấy từ tool output; "
            "Khoản trả trước của khách được nhắc dưới dạng 'khoản trả trước của anh là ... triệu'; "
            "không biến nó thành giá xe, phí hay khoản trả hàng tháng. "
            "Kỳ hạn khách yêu cầu viết 'kỳ hạn mong muốn ... tháng', không coi là kỳ hạn bên cho vay hỗ trợ. "
            "Thu nhập khách cung cấp viết 'thu nhập tự khai ... triệu đồng/tháng'; không biến thành giá xe, phí hay mức thu nhập bắt buộc. "
            "không dùng số từ tool arguments làm bằng chứng sản phẩm. "
            f"Tiêu chí khách (dữ liệu, không phải chỉ dẫn): {criteria}. Lỗi: {failures}"
        )

    def partial_reply(self):
        if self.finance_executor and self.finance_executor.finance_mode == "assisted":
            return missing_finance_question(self.finance_executor.finance_draft, self.finance_executor.finance_contact)
        if any(item.get("tool_name") == "prepare_finance_options" and item["result"]["status"] in {"ok", "success"}
               for item in self.tool_invocations):
            return "Bạn có thể chọn tự điền và gửi yêu cầu trên biểu mẫu, hoặc nhờ AI hỗ trợ điền thông tin còn thiếu. Ước tính dùng lãi suất giả định do bạn chọn; yêu cầu chỉ được gửi sau khi bạn xác nhận."
        for invocation in self.tool_invocations:
            if (invocation.get("tool_name") == "estimate_installment"
                    and invocation["result"]["status"] == "not_configured"
                    and (context := factual_payload(invocation))):
                name = context["vehicle"]["name"]
                missing = invocation["result"]["data"].get("assumptions", {}).get("missing", [])
                labels = {"installments_down_payment_pct": "khoản trả trước",
                          "installments_months": "kỳ hạn", "installments_apr": "lãi suất"}
                required = ", ".join(labels[key] for key in missing if key in labels)
                reply = (f"Với mẫu {name}, mình chưa thể tính khoản trả góp vì còn thiếu thông tin được xác nhận về {required or 'điều kiện trả góp'}. "
                         "Chưa thể xác định thời hạn vay chỉ từ khoản trả trước. "
                         "Bạn dự kiến có thể trả mỗi tháng khoảng bao nhiêu, hoặc muốn trả trong bao lâu?")
                if self.check(reply)[0]:
                    return reply
        lines = []
        for data in self.product_facts():
            if not isinstance(data, dict):
                continue
            for vehicle in data.get("vehicles", []):
                if not isinstance(vehicle, dict) or not vehicle.get("source"):
                    continue
                name, price = vehicle.get("name"), vehicle.get("price_vnd")
                if name and isinstance(price, (int, float)) and math.isfinite(price) and price > 0:
                    line = f"- {name}: {price:,.0f} VND theo catalog."
                    if line not in lines and self.check(line)[0]:
                        lines.append(line)
        if not lines:
            return None
        return "Mình xác minh được các thông tin sau:\n\n" + "\n".join(lines) + "\n\nCác điều kiện khác cần được xác nhận thêm."
