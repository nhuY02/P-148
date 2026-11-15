# 12 — AI viết đáp án từ chứng cứ

**Yêu cầu mới đã triển khai 2026-10-11:** natural_rewrite trên source/tool WriterClient, canonical cùng nghĩa và public hoặc null, answer_parts diễn đạt mới nhưng đủ facts/conditions; verifier kiểm riêng, lỗi dùng nguồn và không lưu đề xuất. Rewrite mới có thêm1verification call, FAQ hit0writer/verifier. Kết quả và giới hạn ở [log](../description/17_natural_writer.md); yêu cầu literal/proposal-only cũ giữ cho lịch sử.

**Trạng thái:** Hoàn thành phần 12 ngày 2026-10-11; test riêng 11/11 OK (mock). Proposal chờ kiểm phần 13, chưa áp dụng vào lời đáp.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 8), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 09_evidence_executor, 10_budget_recommendation, 11_installment_policy.

**Nút flowchart:** I → K.
**File dự kiến khi triển khai:** providers.py, composition.py, logic.py và test writer. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Gửi cho writer QueryFrame cùng EvidenceBundle tối thiểu cần thiết, nêu rõ fact, điều kiện và source ID.
- Yêu cầu writer tạo câu hỏi chuẩn cùng answer_parts; không bổ sung giá, thông số, xe, chính sách hoặc nguồn ngoài bundle.
- Với no_evidence/needs_info, writer chỉ diễn đạt thiếu dữ liệu hoặc câu hỏi bổ sung, không tạo đáp án giả.
- Ghi writer.called và đầu ra để phần 13 xét; không coi model đã được gọi là lời đáp được chấp nhận.

## Luồng của phần này

EvidenceBundle → AI đề xuất canonical_question + answer_parts → validator → hiển thị hoặc fallback.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- Nếu bundle có giá và nguồn của Evo, writer có thể viết một câu tự nhiên về đúng giá và điều kiện đó.
- Nếu bundle không có thời gian sạc AC đã xác minh, writer phải nói thiếu dữ liệu AC, không mượn thời gian sạc tiêu chuẩn.

## Kiểm chứng khi triển khai

- Test writer giả lập trả lời đủ nguồn, bỏ mất điều kiện, thêm số lạ và lỗi provider.
- Đo writer.applied sau bước kiểm ở phần 13; không suy chất lượng từ writer.called.

**Hoàn thành khi:** Writer tạo lời đáp dựa trên bundle mà không sở hữu việc xác minh fact.
