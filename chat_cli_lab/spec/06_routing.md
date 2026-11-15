# 06 — Định tuyến hit, ngoài chủ đề và FAQ miss

**Trạng thái:** Đã triển khai và kiểm chứng ngày 2026-10-11; chi tiết lệnh/kết quả tại [nhật ký phần 06](../description/06_routing.md). Dừng trước phần 07.
**Nguồn:** [Kế hoạch luồng](../PLAN_FAQ_GATE_AI.md) (Task 4), [giải thích flowchart](../report_faq.md).
**Mục tiêu:** Chọn nhánh trả lời sau kiểm FAQ và mức liên quan mà không từ chối nhầm câu mới.
**Đầu ra:** Router có trace và fallback an toàn khi Jev lỗi hoặc chưa chắc.
**Phụ thuộc:** 04_jev_decision, 05_faq_hit_validation.

**Chi tiết:** [task](../task/06_routing.md) · **Log khi thực hiện:** [description](../description/06_routing.md)
