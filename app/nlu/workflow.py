"""Deterministic Layer-1 workflow planning and quick-menu responses."""

from __future__ import annotations

from dataclasses import dataclass

from app.nlu.normalize import normalize
from app.nlu.schema import BudgetKind


@dataclass(frozen=True)
class RecommendationPlan:
    execute_search: bool
    ask_for: tuple[str, ...]


QUICK_MENU_ACTIONS = {
    "best_selling": "Xe bán chạy",
    "payment": "Thanh toán, đặt cọc, trả góp",
    "battery": "Thuê pin, đổi pin",
    "gasoline_compare": "So sánh xe điện và xe xăng",
    "showroom": "Showroom gần nhất",
}


def detect_quick_menu(text: str) -> str | None:
    """Recognize only the documented quick-menu labels and close punctuation variants."""
    plain = normalize(text)["plain"].strip(" .!?\t\n")
    aliases = {
        "best_selling": ("xe ban chay", "ban chay"),
        "payment": ("thanh toan dat coc tra gop", "thanh toan, dat coc, tra gop", "dat coc tra gop"),
        "battery": ("thue pin doi pin", "thue pin, doi pin", "doi pin thue pin"),
        "gasoline_compare": (
            "so sanh xe dien va xe xang",
            "so sanh xe dien va xe may xang",
        ),
        "showroom": ("showroom gan nhat", "cua hang gan nhat", "tim showroom gan nhat"),
    }
    for action, phrases in aliases.items():
        if plain in phrases:
            return action
    return None


def quick_menu_reply(action: str) -> str:
    """Answer menu taps without model calls or unsupported catalog claims."""
    responses = {
        "best_selling": (
            "Danh mục xe hiện chưa đánh dấu mẫu xe bán chạy, nên mình chưa thể liệt kê theo tiêu chí này. "
            "Bạn có thể chọn một mẫu xe cụ thể để mình tra cứu."
        ),
        "payment": (
            "Dữ liệu hiện có chưa chứa hướng dẫn thanh toán hoặc đường dẫn trả góp đã xác minh. "
            "Nếu bạn muốn đăng ký tư vấn trả góp hoặc đặt cọc, hãy nói rõ để mình chuyển yêu cầu đến nhân viên."
        ),
        "battery": "Bạn muốn hỏi thuê pin hay đổi pin cho mẫu xe nào?",
        "gasoline_compare": "Bạn muốn so sánh xe xăng với mẫu xe máy điện nào?",
        "showroom": "Bạn đang ở tỉnh hoặc thành phố nào để mình tra cứu showroom?",
    }
    return responses.get(action, "Bạn chọn nội dung cần hỗ trợ trong menu nhé.")


def recommendation_plan(
    mask: int,
    budget_kind: BudgetKind | str | None,
    *,
    amount_role_unconfirmed: bool = False,
) -> RecommendationPlan:
    """Ask for missing recommendation criteria; search only when all are present."""
    if not 0 <= mask <= 15:
        raise ValueError("mask must be between 0 and 15")
    if amount_role_unconfirmed:
        return RecommendationPlan(False, ("amount_role",))

    has_user = bool(mask & 1)
    has_budget = bool(mask & 2)
    has_distance = bool(mask & 4)
    kind = BudgetKind(budget_kind) if budget_kind is not None else None
    has_purchase_budget = has_budget and kind == BudgetKind.purchase
    has_monthly_budget = has_budget and kind == BudgetKind.per_month

    # A purchase recommendation requires all three accumulated criteria.
    # Monthly affordability is useful context, but cannot stand in for the
    # purchase budget or be sent to the vehicle-price filter.
    can_search = has_user and has_purchase_budget and has_distance
    if can_search:
        return RecommendationPlan(True, ())

    ask_for: list[str] = []
    if not has_user:
        ask_for.append("user_type")
    if has_monthly_budget:
        ask_for.append("budget")
    elif not has_purchase_budget:
        ask_for.append("budget")
    if not has_distance:
        ask_for.append("daily_km")
    # Keep the intake conversational: request one missing criterion per turn.
    return RecommendationPlan(False, tuple(ask_for[:1]))


def clarification_for_plan(plan: RecommendationPlan, *, user_type: str | None = None) -> str:
    if "amount_role" in plan.ask_for:
        return (
            "Khoản tiền bạn vừa nêu là ngân sách mua xe, số tiền dự kiến trả góp mỗi tháng, "
            "hay khoản khác? Mình chưa dùng khoản này để lọc giá xe."
        )
    if "model" in plan.ask_for and "daily_km" in plan.ask_for:
        return "Bạn muốn tìm hiểu mẫu xe nào, và mỗi ngày dự kiến đi khoảng bao nhiêu km?"
    if "intent" in plan.ask_for:
        return "Bạn muốn tư vấn chọn xe, hỏi thông tin mẫu xe hay tìm showroom?"
    if "daily_km" in plan.ask_for and "budget" in plan.ask_for:
        purpose = "đi học" if user_type == "HSSV" else "sử dụng"
        return f"Để tư vấn xe phù hợp cho việc {purpose}, bạn cho mình biết quãng đường mỗi ngày và ngân sách dự kiến nhé?"
    questions = {
        "daily_km": "Bạn thường đi khoảng bao nhiêu km mỗi ngày?",
        "budget": "Ngân sách mua xe bạn dự định khoảng bao nhiêu triệu đồng?",
        "user_type": "Bạn chủ yếu dùng xe để đi học, đi làm hay giao hàng?",
        "budget_role": "Khoản tiền này là ngân sách mua xe hay số tiền trả góp mỗi tháng?",
    }
    return " ".join(questions[key] for key in plan.ask_for if key in questions) or "Bạn cho mình biết thêm nhu cầu nhé?"
