# Hạn mức thời gian và nguồn tư vấn

## Chính sách cấu hình ban đầu

Native bỏ giới hạn lifetime 20 model requests và 50 lượt user trong một hội thoại. History, pending action và model_calls_total vẫn được giữ; tổng model calls là audit, không phải số lượt phải reset. Legacy giữ cơ chế cũ để rollback.

Các mức khởi tạo có thể chỉnh theo vận hành, không phải KPI hoặc mức giá đã được doanh nghiệp phê duyệt:

| Cấu hình | Mặc định |
|---|---:|
| NATIVE_WINDOW_QUOTA_ENABLED | true |
| NATIVE_QUOTA_WINDOW_SECONDS | 14400 (4 giờ) |
| NATIVE_ACCOUNT_CALLS_PER_WINDOW | 120 requests model |
| NATIVE_GLOBAL_CALLS_PER_WINDOW | 12000 requests model |
| NATIVE_GLOBAL_COST_PER_WINDOW_USD | không đặt |

Cửa sổ cố định theo mốc UTC, không phải rolling window tính từ tin nhắn đầu. API trả `resets_at` UTC và `retry_after_seconds`; câu thông báo hiển thị giờ Việt Nam. Mở chat mới hoặc xóa lịch sử không hoàn lại hạn mức. Sau khi cửa sổ đổi, cùng conversation_id có thể tiếp tục; không xóa state. Các câu FAQ phù hợp vẫn chạy trước quota, không tiêu hao model.

API gắn quota với owner đã xác thực. Guest chỉ mở ở development; các guest token mới trên cùng IP dùng chung quota được HMAC theo khóa server, tránh mở chat mới để né hạn mức. Không tin X-Forwarded-For từ client. Nhiều guest sau cùng NAT sẽ dùng chung mức; đây không phải cơ chế định danh người dùng production. Production cần tài khoản xác thực.

CLI là môi trường thử local, dùng identity ổn định theo máy/người dùng OS và file `data/cli_model_usage.sqlite3`. /reset hoặc restart CLI không hoàn lại quota này. CLI không giả làm tài khoản web; hai môi trường có phạm vi quota riêng.

## Reservation và hoàn tất câu hỏi

Trước lượt model, quota store giữ tối đa `AGENT_MAX_ROUNDS + LLM_MAX_RETRIES` lượt còn khả dụng và yêu cầu ít nhất 2 lượt để có thể gọi tool rồi viết đáp án. Mỗi request thật được trừ trước khi gửi provider, kể cả request thất bại. Phần giữ chỗ chưa dùng được trả lại sau turn. Lease hết hạn sau deadline turn + 60 giây để phục hồi khi process chết.

Nếu chỉ còn một request trong reservation, hoặc đã đến vòng cuối, gửi `tool_choice=none` để model kết thúc từ chứng cứ đã có. Đây là bảo đảm chừa cơ hội viết đáp án, không phải cam kết model luôn tạo câu đúng; verifier vẫn có quyền chặn. Per-turn tool/model/deadline caps và chống lặp vẫn hoạt động.

Store dùng database chung với API; PostgreSQL row locks và SQLite BEGIN IMMEDIATE kiểm tra/giữ chỗ nguyên tử giữa các request/process. Cần mọi worker dùng cùng database để hạn mức toàn hệ thống có ý nghĩa. Deployment nhiều máy không được chia database quota riêng.

Đồng thời có request giữ chỗ nhưng chưa dùng không được báo nhầm phải chờ hết cửa sổ: phản hồi riêng yêu cầu thử lại sau vài giây. Khi quota/chi phí đã chạm ngưỡng, trả thời điểm hồi. Nếu store lỗi, không gọi provider; trả thông báo tạm thời, giữ hội thoại.

Giới hạn USD tùy chọn chỉ kiểm chi phí provider đã báo và có đơn giá cấu hình. Request đang chạy có thể vượt ngưỡng mềm; phần unknown được đếm riêng, không giả bằng 0. Request caps + token/output/deadline giới hạn vẫn áp dụng khi chưa có đơn giá. Log `native_quota_limit` phục vụ cảnh báo vận hành; chưa có dashboard hoặc thông báo ra kênh ngoài.

## Hết hạn mức và bàn giao

API trả notice + `quota` metadata và gợi ý “Nhờ nhân viên hỗ trợ”. Khách chọn gợi ý sẽ được hỏi xác nhận; chỉ khi xác nhận server mới tạo ticket qua persistence hiện có. Chuỗi này không gọi model, vẫn dùng được khi hết quota. Không tự gửi tin nhắn, gọi điện hoặc tạo giao dịch thanh toán. Hỗ trợ tiếp tục xử lý pending action đã có mà không cần thêm lượt model.

## Nguồn tư vấn

Server đối chiếu evidence reference với catalog, RAG chunk source_ids và source registry. Chỉ HTTP(S) URL có trong dữ liệu nguồn được hiển thị; không lấy URL từ văn bản model để tạo citation. Nguồn nội bộ không có link được ghi nhãn nội bộ, không giả là tài liệu công khai.

CLI và transcript đã lưu có phần “Nguồn tham khảo”. API trả riêng answer_text và citations qua trường sources để web render khối Nguồn có thể bấm; adapter không còn xóa các dòng có VND/km/URL. Không tự gắn citation cho lời chào, hỏi làm rõ hoặc notice quota không có factual evidence. Prompt yêu cầu tra nguồn cho các câu giải thích/tư vấn; verifier hiện vẫn không phải bộ kiểm chứng đầy đủ mọi mệnh đề ngữ nghĩa. Nguồn tham khảo gắn theo evidence truy xuất, chưa ánh xạ từng mệnh đề đến một source span.

## Triển khai và kiểm tra

Backend khởi động gọi Alembic đến `0006_model_quota`; SQLite in-memory dùng Base.metadata như trước. CLI tự tạo riêng hai bảng quota trong database local, không chạy migration production. Không tự xóa/reset quota của tài khoản để test.

```powershell
.venv/Scripts/python.exe -m pytest tests/test_native_quota.py tests/test_native_citations.py tests/test_quota_migration.py -q
cd frontend
node --test tests/chat-source.test.cjs
npm run typecheck
npm run build
```

Đã kiểm SQLite concurrent/restart/lease expiry, cùng phiên sau hồi hạn mức, guest tạo chat mới, HTTP/SSE, FAQ/handoff khi hết quota và migration lặp an toàn. Chưa chạy integration PostgreSQL hoặc restart deployment đang phục vụ khách; SQL PostgreSQL dùng upsert/row locking của dialect.
