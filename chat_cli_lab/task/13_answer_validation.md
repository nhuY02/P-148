# 13 — Kiểm lời AI và gắn nguồn

**Yêu cầu mới đã triển khai 2026-10-11:** chấp nhận lời rewrite sau code guards + AI review riêng; reject đổi số/đơn vị/xe/ngày, thiếu qualification hoặc nguồn. Citation luôn của code. Lưu proof/hash cùng lời thật; cache không gọi verifier lại khi replay còn đúng. Test negative/restart/related/tool/canonical và writer API thật ở [log](../description/17_natural_writer.md).

**Trạng thái:** Hoàn thành phần 13 ngày 2026-10-11; test riêng 14/14 OK bằng fixture/mock. Xem log về giới hạn diễn đạt/canonical.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 8), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 09_evidence_executor, 12_grounded_writer.

**Nút flowchart:** K → L.
**File dự kiến khi triển khai:** composition.py, logic.py và test kiểm lời đáp/citation. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Đối chiếu canonical_question và answer_parts với QueryFrame/EvidenceBundle về xe, số, đơn vị, điều kiện, phủ định và source ID.
- Loại câu chứa fact lạ, sửa số, đảo ý phủ định hoặc trộn nguồn của xe khác; code tự gắn citation từ bundle.
- Kiểm câu chuẩn không chứa hồ sơ hoặc dữ liệu cá nhân nếu có thể dùng làm FAQ.
- Khi writer lỗi hoặc không qua kiểm, trả câu an toàn dựa trên fact đã kiểm/thiếu dữ liệu và ghi lý do trong trace.

## Luồng của phần này

Đầu ra writer → validator → pass: gắn citation và trả; fail: fallback an toàn, không lưu FAQ.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- Bundle ghi tốc độ 70 km/h mà writer viết 80 km/h → bác bỏ lời writer.
- Writer viết “giá gồm pin” khi chứng cứ chỉ cho “giá chưa gồm pin” → bác bỏ vì sai điều kiện.

## Kiểm chứng khi triển khai

- Test đổi một số, nguồn, tên xe, đơn vị, phủ định và điều kiện; tất cả phải bị chặn.
- Kiểm câu fallback không đưa ra fact mới và trace phân biệt writer.called với writer.applied.

**Hoàn thành khi:** Không có khẳng định không chứng cứ được hiển thị chỉ vì model viết trôi chảy.
