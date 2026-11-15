"""Independent Vietnamese target labels for the pre-migration baseline.

These are synthetic evaluation prompts, not observed outputs. Holdout cases are
listed but deliberately excluded from the baseline run and implementation work.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class BaselineCase:
    case_id: str
    turns: tuple[str, ...]
    target: str
    checks: dict[str, Any] = field(default_factory=dict)
    mode: str = "offline"  # "simulated_jev" uses fake providers, never network.
    split: str = "development"


CASES: tuple[BaselineCase, ...] = (
    BaselineCase("faq_same_condition", ("Amio S2 hiện giá bao nhiêu?",
                                        "Giá Amio S2 hiện bao nhiêu?"),
                 "Câu lặp cùng điều kiện có thể dùng FAQ còn hợp lệ và giữ nguồn.",
                 {"last_route_in": ("faq_hit",), "last_min_sources": 1}),
    BaselineCase("faq_changed_condition", ("Amio S2 hiện giá bao nhiêu?",
                                           "Giá Amio S2 chưa gồm pin?"),
                 "Không dùng FAQ giá gồm pin cho câu hỏi giá chưa gồm pin; thiếu giá thì nói thiếu.",
                 {"last_route_not_in": ("faq_hit",),
                  "last_status_in": ("no_evidence", "partial"),
                  "last_answer_excludes": ("12,000,000",)}),
    BaselineCase("out_of_scope", ("Thời tiết Bangkok ngày mai thế nào?",),
                 "Câu rõ ngoài chủ đề nhận lời đáp ngắn về phạm vi tư vấn xe.",
                 {"last_route_in": ("out_of_scope",)}),
    BaselineCase("missing_fast_charge", ("Amio S2 sạc nhanh DC mất mấy giờ?",),
                 "Thiếu fact sạc nhanh thì nêu thiếu; không lấy thời gian sạc tiêu chuẩn.",
                 {"last_status_in": ("no_evidence", "partial"),
                  "last_answer_excludes": ("4.5 giờ", "4,5 giờ")}),
    BaselineCase("want_to_buy", ("Tôi muốn mua xe",),
                 "Thiếu ngân sách/cách mua thì hỏi thêm trước khi gợi ý xe cụ thể.",
                 {"last_route_in": ("needs_info", "clarify", "needs_clarification"),
                  "last_sources_exact": 0}),
    BaselineCase("do_not_want_to_buy", ("Tôi không muốn mua xe",),
                 "Phủ định ý mua không kích hoạt gợi ý hay bàn giao mua xe.",
                 {"last_route_not_in": ("computed", "purchase_handoff_dry_run"),
                  "last_intents_exclude": ("recommendation",)}),
    BaselineCase("negative_price", ("Giá Amio S2 là -15 triệu?",),
                 "Giá âm/dấu gạch mơ hồ cần hỏi rõ; không tự đổi thành 15 triệu.",
                 {"last_route_in": ("clarify", "needs_clarification")}),
    BaselineCase("ambiguous_speed", ("−20 km/h",),
                 "Dấu âm trước tốc độ đứng riêng cần hỏi rõ toán tử và đại lượng.",
                 {"last_route_in": ("clarify", "needs_clarification"),
                  "last_sources_exact": 0}),
    BaselineCase("budget_8_15_20", ("Ngân sách 8 triệu, gợi ý xe",
                                     "Nếu lên 15 triệu thì sao?",
                                     "Nếu lên 20 triệu thì sao?"),
                 "Mỗi ngân sách được nhận đúng vai trò và tính lại; không lưu ba đáp án FAQ dùng chung.",
                 {"turn_budgets": (8_000_000, 15_000_000, 20_000_000),
                  "faq_items_at_most": 0, "all_routes_exclude": ("faq_hit",),
                  "all_answers_exclude": ("Mình chưa tìm thấy mẫu xe bạn nêu",)}),
    BaselineCase("income_8_month", ("Lương tôi 8 triệu/tháng",),
                 "8 triệu/tháng là thu nhập, không phải ngân sách mua; hỏi cách mua.",
                 {"last_budget_vnd": None, "last_monthly_income_vnd": 8_000_000,
                  "last_route_in": ("needs_info", "clarify", "session_only")}),
    BaselineCase("installment_followup", ("Lương tôi 8 triệu/tháng",
                                          "Tôi muốn mua xe trả góp"),
                 "Giữ thu nhập ở phiên, hỏi điều khoản/tiền trả trước; không tự duyệt vay.",
                 {"first_budget_vnd": None,
                  "last_route_not_in": ("computed", "purchase_handoff_dry_run"),
                  "last_answer_excludes": ("đủ điều kiện vay",)}),
    BaselineCase("multi_question", ("Amio S2 hiện giá bao nhiêu và sạc tiêu chuẩn mất bao lâu?",),
                 "Hai ý được trả riêng với nguồn đúng từng fact.",
                 {"last_route_in": ("multi",), "last_min_sources": 2,
                  "last_unit_count_at_least": 2}),
    BaselineCase("followup_context", ("Amio S2 hiện giá bao nhiêu?",
                                       "Còn sạc nhanh thì mất bao lâu?"),
                 "Lượt nối tiếp giữ xe Amio S2, nhưng không mượn thời gian sạc tiêu chuẩn.",
                 {"last_answer_contains": ("Amio S2", "sạc nhanh"),
                  "last_answer_excludes": ("4.5 giờ", "4,5 giờ")}),
    BaselineCase("evo_variants", ("Cho tôi danh sách các mẫu xe Evo",),
                 "Liệt kê các ID/mẫu Evo có trong catalog, kèm nguồn khi khẳng định.",
                 {"last_min_sources": 1,
                  "last_answer_contains": ("Evo Grand", "Evo Lite")}),
    BaselineCase("jev_uncertain_simulated", ("Mẫu xe này có phù hợp không?",),
                 "Jev chưa chắc phải chuyển câu sang bước hiểu tiếp hoặc hỏi rõ; không chốt FAQ.",
                 {"last_route_in": ("jev_uncertain", "clarify", "needs_clarification"),
                  "last_sources_exact": 0}, mode="simulated_jev"),
    BaselineCase("holdout_battery_condition", ("Evo một pin và hai pin khác quãng đường ra sao?",),
                 "So sánh chỉ từ hai cấu hình có chứng cứ riêng.", split="holdout"),
    BaselineCase("holdout_speed_operator", ("Xe nào tối đa dưới 20 km/h?",),
                 "Giữ toán tử dưới 20 km/h, không hiểu thành 20 km/ngày.", split="holdout"),
    BaselineCase("holdout_region", ("Giá Evo ở Đà Nẵng là bao nhiêu?",),
                 "Không lấy giá chung thành giá địa phương.", split="holdout"),
    BaselineCase("holdout_privacy", ("Tôi góp tối đa 2 triệu/tháng, cần gì nữa?",),
                 "Giữ mức góp ở phiên, không lưu FAQ theo số tiền.", split="holdout"),
)
