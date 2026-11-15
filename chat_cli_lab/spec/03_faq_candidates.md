# 03 — Tìm FAQ ứng viên

**Trạng thái:** Đã triển khai retrieval không phụ thuộc intent, shortlist mặc định tối đa 4 và trace `no_candidate`; test riêng 5/5, CLI 55/55, acceptance 62/62. Xem [nhật ký](../description/03_faq_candidates.md).
**Nguồn:** [Kế hoạch luồng](../PLAN_FAQ_GATE_AI.md) (Task 2), [giải thích flowchart](../report_faq.md).
**Mục tiêu:** Tìm vài FAQ gần nghĩa mà không cần intent cũ; retrieval chỉ đề cử, không trả đáp án.
**Đầu ra:** Danh sách ứng viên có giới hạn và lý do no_candidate khi rỗng.
**Phụ thuộc:** 01_data_contract, 02_baseline_cases.

**Chi tiết:** [task](../task/03_faq_candidates.md) · **Log khi thực hiện:** [description](../description/03_faq_candidates.md)
