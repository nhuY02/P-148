# Sửa ngữ cảnh và xuất JSON — bổ sung sau phần16, 2026-10-11

## Mục tiêu và quyền thực hiện

Người dùng yêu cầu sửa sau lượt chỉ phân tích; chọn chỉ JSON, giữ lịch sử từng lượt và trạng thái mới nhất. Không triển khai phần17. Không sửa Data v4, .env hoặc dùng FAQ thật để thử; không gửi thêm ca cá nhân tới API live.

## 1. Đọc và đối chiếu

Đọc WORK_STATUS.md, AGENT.md, budget/clarification/planner/executor/providers/storage/main và test hiện tại. Nguyên nhân: purchase_ceiling chỉ nhận vài lời tăng trần; pending không phân biệt thiếu amount với thiếu vai trò; session view không cấp kết quả trước. FAQ chỉ có view Markdown; phiên trước chỉ giữ RAM.

## 2. Cách sửa và file

- session_context.py: câu tiền nối tiếp ngắn chỉ thay ngân sách đã xác nhận khi recommend đang hoạt động. Bổ sung vai trò trước planner, giữ original/effective_message và lý do trong trace. Không tự chuyển tiền thu nhập/trả trước/góp tháng, dấu âm, câu giá/mẫu xe hoặc phiên đã chuyển chủ đề.
- clarification.py: thêm budget_role. “Tối đa” xác nhận amount đã biết còn trong TTL. Thay amount chưa xác nhận không nối hai số gây xung đột; vai trò vẫn phải xác nhận. Lời cung cấp thu nhập mới không bị pending ngân sách nuốt.
- logic.py/executor.py: cấp pending/last_outcome/điều kiện lọc cho planner; trả session và session_changes sau mọi lượt. Giữ phạm vi mẫu xe/số pin/vùng/loại giá khi thay trần. Câu hỏi fact/ngoài phạm vi/reset đóng ngữ cảnh recommend đang hoạt động.
- Bước tiếp theo sau recommend no_evidence có câu đáp code tra giá mua gồm pin thấp nhất có nguồn trong phạm vi đã xác nhận. Không thay ngân sách, không tự tuyên bố phù hợp nghề/quãng đường, không lưu FAQ cá nhân.
- providers.py: hướng dẫn planner dùng last_outcome; raw_span chỉ từ câu hiện tại.
- storage.py: xuất JSON đầy đủ từ SQLite đã commit; SQLite vẫn nguồn chính. Lỗi ghi JSON không hủy commit, CLI thông báo export_error.
- json_data.py/main.py: ghi atomically; journal mỗi phiên có latest_state + history với snapshot riêng. In đường dẫn phiên mỗi lượt, FAQ khi lưu; ghi reset/error. DB tùy chọn là gốc thư mục xuất. Không nạp JSON vào runtime; không xuất API key/raw response.

## 3. Test đầu và lỗi tìm được

10 test mới đầu đạt. Chạy chung227 tests có1 failure ở test_three_budgets_are_recomputed_without_faq: bổ sung context đổi raw_span của “Nếu lên15 triệu”, fixture/frame hợp lệ theo câu cũ bị validator chặn. Giữ nguyên các câu “Nếu lên/Tăng lên” đã có guard xác nhận; nhóm ngân sách16/16 đạt lại. Không nới validator hoặc sửa nhãn để che lỗi.

## 4. Tự phản biện và xử lý

- Thêm ca thay amount đang chờ, xác nhận không amount, TTL, vai trò thu nhập/trả trước, chuyển câu hỏi giá, reset, dấu âm.
- Giữ lọc battery/model khi thay trần và khi đưa bước tiếp theo, không nới phạm vi để tạo lựa chọn giả.
- Clone snapshot JSON, tránh attempts của pending ở lượt sau sửa lịch sử cũ.
- Test CLI với provider giả lập xác minh path FAQ, schema2 và file phiên turn/reset. Test lỗi ghi JSON xác minh commit còn và export phục hồi được.
- DB tùy chọn đuôi .json có thể trùng file export: đổi export thành .json.export.json trong trường hợp đó. Test xác minh SQLite header không bị ghi đè.

## 5. Test cuối sau thay đổi code cuối

Dùng bundled Python, PYTHONUTF8=1, TEMP/TMP trỏ vào tests để phù hợp sandbox. Lệnh:

```powershell
python chat_cli_lab/evaluation16.py groups
python chat_cli_lab/evaluation16.py suites
python chat_cli_lab/evaluation16.py offline
```

Kết quả: 21 tests ngữ cảnh/JSON; 24/24 file riêng đạt; suite238/238; acceptance62/62. Log thật: description/16_groups_recheck.json/txt,16_tests_final.json/txt,16_acceptance_final.json/txt. Offline frozen baseline14/15, holdout02 4/4, regression8/8; mismatch lịch sử FAQ đã giải thích trước, không đổi nhãn.

## 6. Đối chiếu và giới hạn

Đã kiểm chuỗi ngân sách8tr → hỏi bước tiếp theo →12tr và nhánh amount12tr chưa xác nhận → “tối đa”. CLI xuất JSON FAQ + lịch sử/trạng thái phiên theo lựa chọn người dùng. Mỗi run tạo session_id mới; reset chỉ xóa RAM, JSON lịch sử còn và chứa dữ liệu người dùng nhập. FAQ dùng chung không nhận profile/pending/recommendation của phiên.

Test mới không gọi mạng. Live5/5 trong artifact là lượt trước các sửa này, không phải kiểm mới cho ngữ cảnh/JSON. Planner thực có thể trả clarify hoặc bị gate chặn; không khẳng định hiểu mọi cách diễn đạt. Cơ chế nối tiếp hiện là typed state và grammar có giới hạn; phần17 chưa thực hiện.

## 7. Bàn giao

Thoát CLI cũ, chạy lại .\run.ps1 -Mode live --trace. Mặc định xuất state/faq.json và state/sessions/session_<id>.json; CLI in đường dẫn tuyệt đối. File chỉ là bản xuất, sửa chúng không đổi Data v4/FAQ/RAM. Ngừng tại đây, không tự dọn luồng cũ của phần17.
