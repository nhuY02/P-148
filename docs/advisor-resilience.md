# Phục hồi lỗi tạm thời của trợ lý tư vấn

Runtime native phân biệt lỗi mạng, hết thời gian chờ, dịch vụ AI tạm lỗi,
giới hạn tần suất, lỗi quyền truy cập, dữ liệu trả về sai cấu trúc và lỗi đọc
dữ liệu xe. Không biến lỗi đọc dữ liệu thành kết luận sản phẩm không có thông tin.

## Thử lại có giới hạn

- `AGENT_MODEL_MAX_RETRIES=2`: tối đa hai lần thử thêm cho một yêu cầu mô hình.
- `AGENT_RETRY_INITIAL_DELAY=0.25`, `AGENT_RETRY_MAX_DELAY=2`: thời gian chờ
  tăng theo cấp số nhân và có trần; mặc định hai lần chờ là 0,25 và 0,5 giây.
- Chỉ thử lại lỗi kết nối, timeout và HTTP 408/429/500/502/503/504.
  Lỗi xác thực, yêu cầu không hợp lệ, thiếu tiền/hạn mức tài khoản nhà cung cấp
  và lỗi lập trình dừng ngay. Phản hồi sai cấu trúc vẫn dùng cơ chế sửa riêng hiện có.
- Tôn trọng `Retry-After` dạng số giây hoặc ngày giờ HTTP. Nếu phải chờ lâu hơn
  trần cấu hình, dừng thay vì gửi lại trước thời điểm nhà cung cấp cho phép.
- Mỗi lần gửi, kể cả thất bại, tính vào giới hạn số lượt và hạn mức dùng chung
  hiện có. Không tăng hạn mức để phục vụ retry. Từng lần gọi có timeout; mọi
  lần thử và thời gian chờ đều nằm trong thời hạn xử lý một lượt hội thoại.
- SDK không tự retry thêm. Hủy xử lý được truyền tiếp, không tự gửi lại.
- Chỉ gửi lại yêu cầu tới mô hình; không phát lại toàn bộ lượt hội thoại hoặc
  công cụ ghi dữ liệu. Tạo hồ sơ vẫn cần khách xác nhận và dùng khóa chống trùng.
  Đọc thông số xe vẫn có tối đa một lần thử lại riêng trong giới hạn bước công cụ.
- Không suy đoán số token/chi phí của lần gọi lỗi nếu nhà cung cấp không trả usage.

## Chẩn đoán

Nhật ký `advisor_diagnostic` gồm mã đối chiếu cho từng lượt (`trace_id`), mã HTTP
request hợp lệ nếu có, bước xử lý, số lần gọi, loại lỗi, trạng thái HTTP, thời gian
và quyết định thử lại/dừng. Các sự kiện chính:

- `model_attempt_failed`, `model_attempt_complete`, `model_attempt_cancelled`.
- `model_retry_scheduled`, `model_retry_stopped`, `scope_validation_failed`.
- `tool_complete`, `read_retry_scheduled`, `turn_complete`, `turn_cancelled`.

Những sự kiện mới chỉ nhận danh sách trường được cho phép; không ghi câu hỏi,
lịch sử chat, tham số công cụ, nội dung exception, mật khẩu, token hay thông tin
liên hệ. Các thay đổi này không phải cuộc kiểm toán toàn bộ nhật ký có sẵn.

## Kiểm tra

`python -m pytest tests/test_advisor_resilience.py tests/test_native_scope.py tests/test_native_tool_calling.py tests/test_native_quota.py tests/test_vehicle_fact_answers.py tests/test_native_finance_flow.py -q`

Kiểm tra offline dùng mô hình giả lập và DB SQLite tách biệt, gồm lỗi liên tiếp,
phục hồi, giới hạn thời gian/hạn mức, hủy xử lý, bảo vệ nội dung nhật ký và không
tạo trùng hồ sơ sau lỗi kết nối.

`python scripts/check_vehicle_fact_stability.py --live --repeat 5 --output reports/advisor-stability-2026-10-19.json`

Bộ live gồm 12 tình huống: hỏi giá/thông số, khẩu ngữ, thiếu dấu, hỏi tiếp,
đổi mẫu/cấu hình và phục hồi sau lỗi kết nối/timeout được chèn giả lập trước lần
gọi AI thật. Hai lỗi chèn này không chứng minh nhà cung cấp đã thực sự gặp sự cố.
Mỗi tình huống kiểm tra số liệu, nguồn và độ nhất quán giữa các lần hỏi;
FAQ tắt trong tiến trình để kiểm tra khả năng hiểu câu hỏi của mô hình.
Lệnh có phát sinh chi phí AI, nhưng hội thoại chỉ nằm trong bộ nhớ, không tạo
tài khoản hoặc hồ sơ thật. Báo cáo chỉ lưu kết quả và dấu vân tay câu trả lời.

Kết quả local ngày 19/10/2026: 109/109 kiểm tra offline và 60/60 lượt live đạt;
12/12 tình huống có câu trả lời nhất quán qua năm lần hỏi. Backend local đã
khởi động lại với runtime native, hai lần thử thêm, chờ ban đầu 0,25 giây và
trần 2 giây; `/health` trả `ok`. Chưa triển khai lên máy chủ EC2.
