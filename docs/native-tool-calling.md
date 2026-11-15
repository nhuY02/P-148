# Native tool calling

Runtime mới nằm trong `app/agent/tool_calling/`. LLM nhận danh sách function tool, tự chọn tên và tham số; Python kiểm tra schema, giới hạn và thực thi registry handler. Không dùng intent hoặc keyword để chọn tool trên nhánh này. Intent trả về API chỉ là metadata suy ra từ tool đã thực thi.

## Bật và rollback

Đặt `AGENT_RUNTIME=native` trong môi trường backend rồi khởi động lại tiến trình. Tạo cuộc hội thoại mới để dùng native. Phiên legacy đang có lịch sử tiếp tục chạy legacy; phiên native lưu `runtime=native`, `state_version=2` trong JSON state và tiếp tục dùng native khi cấu hình mặc định đổi.

Đặt `AGENT_RUNTIME=legacy` và khởi động lại để rollback các phiên mới. Không tự chuyển phiên đang chạy sang runtime khác và không tự fallback sang keyword router khi provider lỗi. Metadata hội thoại nằm trong state JSON; từ 2026-10-16 hạn mức theo thời gian cần migration `0006_model_quota` cho hai bảng quota.

Provider/base URL và model lấy từ `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `EXECUTOR_MODEL`. Provider phải hỗ trợ Chat Completions với `tools`, `tool_choice`, và `tool_call_id`; cần chạy smoke test với cấu hình thực tế khi đổi provider/model. Tham khảo [OpenAI Function calling](https://developers.openai.com/api/docs/guides/function-calling).

## Giới hạn và hành vi

- `AGENT_MAX_ROUNDS=6`: số vòng model để chọn tool và trả lời; tối đa một lượt repair riêng theo `LLM_MAX_RETRIES` hiện có.
- `MAX_TOOL_STEPS=5`: số đề xuất tool được phép thực thi trong lượt, kể cả khi model trả batch. Đề xuất vượt giới hạn nhận lỗi, không chạy handler.
- `AGENT_TURN_TIMEOUT=90`, `AGENT_TOOL_TIMEOUT=15`: deadline tổng và timeout chờ tool đọc. Python không cưỡng bức dừng thread đọc đang chạy khi hết thời gian; thread không được dùng cho tool ghi.
- `AGENT_OUTPUT_CHARS=30000`: output vượt giới hạn trả lỗi yêu cầu thu hẹp; không cắt JSON giữa chừng. Tool tra một xe bỏ bản sao `raw` quá lớn nhưng giữ các facts và nguồn.
- Lỗi provider, budget, vòng lặp không tiến triển hoặc verifier không đạt trả phản hồi giới hạn; không chuyển sang legacy để đoán tool.
- Mỗi request model, kể cả request lỗi, tính vào hạn mức tài khoản và toàn hệ thống theo cửa sổ thời gian. Tổng lượt/chi phí hội thoại native chỉ là số liệu audit, không khóa chat vĩnh viễn ở 20 lượt. Chi phí/token không được provider báo hoặc chưa cấu hình giá giữ `null`; giới hạn USD là ngưỡng mềm trên phần chi phí đã biết, không bảo đảm chi phí tuyệt đối khi thiếu usage/đơn giá. Chi tiết: `docs/native-usage-and-sources.md`.
- Verifier tái sử dụng kiểm tra số liệu/model/cam kết hiện có; không phải bộ kiểm chứng đầy đủ ngữ nghĩa. Smoke/eval phải kiểm tra nội dung, không chỉ xem `used_tools`.

## Tiêu chí khách và thông số sản phẩm

Native dùng `TurnEvidence` để tách tiêu chí lấy từ các lượt user khỏi dữ liệu sản phẩm do tool trả về. Các tham số thực thi đã validate được giữ ở invocation/tool result, nhưng không trở thành bằng chứng giá hoặc thông số sản phẩm. Các trường `inputs`, `inputs_used`, `requested_budget_vnd` bị loại khỏi phần facts dùng kiểm chứng.

Verifier cho phép nhắc số khách cung cấp trong các cụm tiêu chí rõ nghĩa như “ngân sách khoảng 30 triệu” hoặc “quãng đường 15 km/ngày”. Giá/thông số xe trong cùng câu vẫn phải qua kiểm tra evidence sản phẩm; không whitelist mọi lần xuất hiện của số 30. Các cách diễn đạt ngoài các cấu trúc được hỗ trợ có thể vẫn cần repair; đây chưa phải bộ phân tích đầy đủ mọi khẳng định tiếng Việt.

`search_vehicles` native có `budget_mode=near` cho “tầm/khoảng”, ưu tiên giá gần mức ngân sách; `max` giữ lựa chọn đa dạng dưới trần giá. Cơ chế nới ngân sách hiện có vẫn được đánh dấu trong output. Legacy giữ default `max`.

Nếu cả draft và repair không qua kiểm chứng nhưng có danh sách xe với giá và nguồn hợp lệ, runtime trả phần danh sách đã xác minh (`stop=partial_verified`) thay vì bỏ toàn bộ kết quả. Nội dung khác không được tự suy diễn.

## Xác nhận tool ghi

`handoff_to_human` và `create_complaint_ticket` trước hết tạo pending action trong state, chưa ghi ticket. Server hiển thị nội dung và yêu cầu xác nhận. Lượt kế tiếp người dùng trả lời `xác nhận`/`đồng ý`/`ok` (hoặc `yes`/`confirm`), model gọi lại đúng tool và tham số đã lưu thì server mới chuẩn bị ticket. `hủy`/`không` xóa yêu cầu chờ và chặn tool ghi trong lượt đó.

Session do server cấp, không nằm trong schema tool. ID ticket xác định từ pending action; retry cùng xác nhận sau restart không tạo ID khác. Ticket và state được commit qua `save_turn()` hiện có. Đây là cơ chế ghi nhận nội bộ, không thực hiện đặt cọc/thanh toán hoặc phê duyệt tín dụng. Nội dung pending được che số điện thoại/ID trước khi persist.

## Kiểm tra

```powershell
.venv/Scripts/python.exe -m pytest tests/test_native_tool_calling.py tests/test_session_ownership.py tests/test_conversation_persistence.py tests/test_contracts.py tests/test_calculation_tools.py tests/test_read_only_tools.py -q
.venv/Scripts/python.exe -m ruff check app/agent/tool_calling tests/test_native_tool_calling.py eval/native_tool_smoke.py
.venv/Scripts/python.exe -m eval.native_tool_smoke --live
```

Lệnh cuối dùng token thật và chỉ expose tool đọc. Lưu báo cáo tại `reports/native_tool_smoke.json`, gồm câu hỏi thử, phản hồi model, tool đã gọi và kết quả kiểm tra. Bộ thử live nhỏ xác nhận tương thích và vài hành vi; không thay thế tập nghiệm thu nghiệp vụ đầy đủ.

Trace runtime ghi tool name, call ID, status, thời gian và fingerprint tham số, không ghi toàn bộ tham số/kết quả. API và SSE giữ contract cũ; progress phản ánh bước LLM và tool thực tế. Các lời gọi cùng tool được giữ riêng theo call ID trong lượt, không ghi đè bằng tên tool.
