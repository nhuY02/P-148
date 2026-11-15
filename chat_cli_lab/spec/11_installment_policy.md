# 11 — Tư vấn trả góp theo dữ liệu đã xác minh

**Trạng thái:** Hoàn thành phần 11 ngày 2026-10-11; test riêng 14/14 OK. Dữ liệu thật thiếu điều khoản vay; phép tính chỉ kiểm bằng fixture tổng hợp. Xem log và giới hạn.
**Nguồn:** [Kế hoạch luồng](../PLAN_FAQ_GATE_AI.md) (Task 7), [giải thích flowchart](../report_faq.md).
**Mục tiêu:** Xử lý thu nhập và điều kiện trả góp riêng khỏi giá mua trả thẳng; chỉ tính khi Data v4 đủ điều khoản.
**Đầu ra:** Câu hỏi bổ sung, phép tính có nguồn nếu đủ dữ liệu, hoặc lời báo thiếu điều khoản.
**Phụ thuộc:** 07_queryframe_planner, 09_evidence_executor, 10_budget_recommendation.

**Chi tiết:** [task](../task/11_installment_policy.md) · **Log khi thực hiện:** [description](../description/11_installment_policy.md)
