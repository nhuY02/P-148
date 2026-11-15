# 16 — Đánh giá toàn luồng

**Trạng thái:** Phần 16 đạt các kiểm thử đã đo sau rà/sửa từng nhóm ngày 2026-10-11. Chạy riêng 23 file: đạt; test chung 217/217, acceptance 62/62; live 5/5 ca, writer applied 5/5; regression mới 8/8, holdout02 4/4. Baseline02 offline giữ nguyên 14/15 vì chính sách FAQ mới. Dừng trước phần 17; xem EVALUATION16_REPORT.md và log.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 10), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 02_baseline_cases, 03–15 đã triển khai.

**Nút flowchart:** Toàn flowchart.
**File dự kiến khi triển khai:** Acceptance/evaluation fixture, báo cáo kết quả và các test liên quan. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Chạy test gốc, acceptance offline, chuỗi nhiều lượt và tập holdout tiếng Việt chưa dùng để viết quy tắc.
- Kiểm live trên câu công khai; với câu chứa thông tin cá nhân, chỉ gọi API khi có phép tương ứng.
- Ghi FAQ hit sai, từ chối nhầm, QueryFrame, fact/nguồn, lời đáp, writer.applied, số API call, độ trễ và chi phí.
- So với baseline Task 02; không điền số giả hoặc suy kết quả từ một vài ví dụ. Nếu chưa đạt, ghi lỗi và sửa đúng phần gây lỗi rồi đo lại.
- Chỉ đặt ngưỡng chấp nhận về độ trễ, chi phí hoặc chất lượng sau khi có baseline thực đo; ghi cả giới hạn của phép đo.

## Luồng của phần này

Tập ca có nhãn → chạy luồng → so đầu ra/nguồn/route với kỳ vọng → báo đạt/chưa đạt và giới hạn.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- “Gợi ý xe” chưa có ngân sách phải hỏi ngân sách; “lương 8 triệu/tháng” không bị coi là ngân sách.
- Câu ngoài chủ đề rõ được chặn, câu có liên quan nhưng thiếu Data v4 báo thiếu chứng cứ, không bị chặn như ngoài chủ đề.

## Kiểm chứng khi triển khai

- Tập holdout độc lập với ca dùng phát triển; kiểm công bố số ca, số pass/fail và điều kiện môi trường.
- Không chuyển sang phần 17 nếu còn FAQ sai điều kiện, fact không nguồn hoặc trả lời theo tham số bị dùng lại sai.

**Hoàn thành khi:** Có bằng chứng định lượng và ví dụ lỗi thật cho quyết định chuyển runtime.
