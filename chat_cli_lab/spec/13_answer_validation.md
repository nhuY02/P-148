# 13 — Kiểm lời AI và gắn nguồn

**Bổ sung hiện hành 2026-10-11:** natural_writer kiểm số/cặp đơn vị/xe/ngày/PII/citation và semantic review entailment/coverage/canonical equivalent; source/tool không còn bắt literal. Chứng cứ/conditions đúng record cho allowance; source/proof cache revalidate mỗi hit. Verifier model không phải chứng minh hình thức. [Log/test](../description/17_natural_writer.md); validator literal cũ còn cho fixtures.

**Trạng thái:** Hoàn thành phần 13 ngày 2026-10-11; test riêng 14/14 OK bằng fixture/mock. Xem log về giới hạn diễn đạt/canonical.
**Nguồn:** [Kế hoạch luồng](../PLAN_FAQ_GATE_AI.md) (Task 8), [giải thích flowchart](../report_faq.md).
**Mục tiêu:** Code kiểm mọi khẳng định trong answer_parts trước khi hiển thị; sai thì dùng câu an toàn.
**Đầu ra:** Lời đáp được chấp nhận có citation đúng hoặc fallback có trace lý do.
**Phụ thuộc:** 09_evidence_executor, 12_grounded_writer.

**Chi tiết:** [task](../task/13_answer_validation.md) · **Log khi thực hiện:** [description](../description/13_answer_validation.md)
