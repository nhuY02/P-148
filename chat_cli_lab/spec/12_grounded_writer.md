# 12 — AI viết đáp án từ chứng cứ

**Bổ sung hiện hành 2026-10-11:** source/tool production cho writer diễn đạt lại canonical/parts tự nhiên; guard source/numeric/unit/date/entity và semantic verifier riêng trước hiển thị/lưu. Giữ part ID/count/order, không tóm tắt bỏ fact; QueryFrame fixtures cũ còn literal. [Log/test](../description/17_natural_writer.md). Trạng thái proposal-only bên dưới là lịch sử phần12.

**Trạng thái:** Hoàn thành phần 12 ngày 2026-10-11; test riêng 11/11 OK (mock). Proposal chờ kiểm phần 13, chưa áp dụng vào lời đáp.
**Nguồn:** [Kế hoạch luồng](../PLAN_FAQ_GATE_AI.md) (Task 8), [giải thích flowchart](../report_faq.md).
**Mục tiêu:** Model viết câu chuẩn và lời đáp tự nhiên chỉ từ QueryFrame và EvidenceBundle đã kiểm.
**Đầu ra:** Canonical question đề xuất và answer_parts để bộ kiểm ở phần 13 xét.
**Phụ thuộc:** 09_evidence_executor, 10_budget_recommendation, 11_installment_policy.

**Chi tiết:** [task](../task/12_grounded_writer.md) · **Log khi thực hiện:** [description](../description/12_grounded_writer.md)
