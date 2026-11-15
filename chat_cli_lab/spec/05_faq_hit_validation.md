# 05 — Kiểm FAQ hit trước khi trả

**Trạng thái:** Đã triển khai kiểm FAQ hit với lý do valid/invalid; kết quả và giới hạn ở [nhật ký](../description/05_faq_hit_validation.md).
**Nguồn:** [Kế hoạch luồng](../PLAN_FAQ_GATE_AI.md) (Task 3), [giải thích flowchart](../report_faq.md).
**Mục tiêu:** Code kiểm FAQ Jev chọn có cùng điều kiện, còn hạn và đúng nguồn; chỉ khi đạt mới trả cache.
**Đầu ra:** Kết quả valid/invalid với lý do cụ thể cho từng FAQ ứng viên.
**Phụ thuộc:** 03_faq_candidates, 04_jev_decision.

**Chi tiết:** [task](../task/05_faq_hit_validation.md) · **Log khi thực hiện:** [description](../description/05_faq_hit_validation.md)
# Bổ sung FAQ alias 2026-10-11

Direct source schema3 có thể nhận alias sau AI equivalent>=0.90 và code scope/numeric/public/source/TTL/hash replay trước/sau call. Alias hit không gọi model; rewrite xóa alias. Câu khác điều kiện/nhiều ý/feedback không nhận alias chỉ vì liên quan. Tool/related-only chưa hỗ trợ alias. [Log](../description/17_faq_equivalence.md).
