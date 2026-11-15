# Kết quả triển khai native tool calling

Ngày: 2026-10-15.

## Đã triển khai

- Runtime model-directed có registry 14 tool đọc/ghi, native function calls và vòng lặp nhiều bước. Không qua `_intent`, `_gate` hoặc dispatch intent của legacy.
- Schema Pydantic tại boundary, lỗi theo call ID, timeout, giới hạn request/tool, chống loop không tiến triển, verifier và repair không cho tool ghi.
- Kết quả nhiều lần gọi cùng tool giữ độc lập trong turn; adapter tổng hợp nguồn/card/memory cho API hiện tại.
- Tool ghi qua pending confirmation, server cấp session và ticket ID ổn định qua retry/restart; commit cùng state qua persistence hiện có.
- Pin runtime theo conversation, hỗ trợ state cũ và cấu hình rollback cho phiên mới.
- Bật `AGENT_RUNTIME=native` trong `.env` local; cần reload/restart backend và tạo chat mới. `.env.example` vẫn để legacy nhằm rollout có kiểm soát ở môi trường khác.
- Sửa verifier tránh dùng số trong trường ghi chú làm bằng chứng. Củng cố fixture offline để giá trị rỗng không rơi về API key từ `.env` khi `env_ignore_empty=True`.

## Kiểm chứng

- Bộ focused gồm native runtime, HTTP chat/stream, ownership, persistence, contracts, calculations và read-only tools: 56 tests đạt; `external_provider_attempts=0`.
- Ruff cho module mới, eval và test mới đạt; `git diff --check` đạt.
- Smoke với provider/model cấu hình local thật: 3/3 ca đạt sau khi hiệu chỉnh mô tả tool: màu Kyo, so sánh Kyo–Viper, tham chiếu “mẫu thứ hai”. Kết quả và assistant tool-call messages nằm trong `native_tool_smoke.json`. Không expose tool ghi trong live smoke.
- Lần smoke đầu phát hiện model nhầm tên xe thành color filter và một reply so sánh không qua verifier; đã làm rõ mô tả color tool và cấm tự tính chênh lệch khi tool không cung cấp. Báo cáo JSON hiện tại là lượt chạy lại sau sửa, không phải kết quả lần đầu.
- Chạy rộng 101 tests liên quan trước khi bổ sung hai test cuối: 99 đạt, 2 lỗi legacy về `path` intake và mask ngân sách. Đối chiếu trực tiếp `app/graph.py` tại HEAD trong memory với cùng cấu hình offline cho kết quả `path=rule`, `mask=10` như lỗi hiện tại; đây không phải hồi quy từ nhánh native.
- Thu thập toàn bộ `tests/` còn 5 lỗi import: các test tham chiếu `src.db`, `src.agent`, `src.api`, `src.rag` không tồn tại trong checkout. Không sửa hoặc bỏ các test đó để tạo kết quả xanh giả.

## Giới hạn còn lại

- Đây là triển khai local, chưa restart dịch vụ hoặc publish deployment. Các phiên legacy giữ runtime cũ.
- Bộ live smoke nhỏ xác nhận protocol và ba hành vi, không thay thế nghiệm thu toàn bộ nghiệp vụ hoặc đo p50/p95 trên tập đủ lớn. Chưa có tiêu chí chi phí/latency do chủ sản phẩm chốt.
- Chi phí live trả `null` vì chưa có đơn giá được cấu hình; giới hạn số request vẫn hoạt động. Verifier hiện có kiểm số/model/cam kết, chưa bảo đảm đầy đủ ngữ nghĩa.
- Read-tool timeout ngừng chờ kết quả; Python không kill thread đang chạy. Tool ghi không chạy trong thread.
- Legacy vẫn tồn tại để rollback; chưa loại bỏ classifier và các test legacy. Chưa triển khai audit UI riêng hoặc trace toàn bộ nội dung người dùng.
