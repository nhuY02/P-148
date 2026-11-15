# 08 — Hỏi làm rõ và nhớ câu đang chờ

**Ngày:** 2026-10-11, Asia/Bangkok. **Trạng thái:** hoàn thành riêng phần 08; dừng trước phần 09. Người dùng yêu cầu chỉ chạy test riêng, test chung để lượt sau.

## Nhật ký thực hiện

1. Đọc WORK_STATUS trước, kiểm code thực tế phần 07, AGENT/spec/task/description phần 08, Task 5 trong kế hoạch và flowchart. Runtime chưa giữ câu chờ; câu trả lời ngắn được parse như một câu độc lập.
2. Thêm `clarification.py`: pending trong RAM gồm `raw_message`, `confirmed_conditions`, `clarification_question`, `missing`, `created_at`, `attempts`. Chọn TTL 600 giây bằng clock monotonic; hai lời đáp không phù hợp liên tiếp làm câu chờ hết hiệu lực. Reset xóa pending và hồ sơ; “hủy/bỏ qua/đổi chủ đề” hủy câu chờ. Câu hỏi mới có dấu hiệu rõ được xử lý độc lập.
3. Bọc `ChatLab.answer` quanh xử lý một lượt: lưu pending khi clarify/thiếu điều kiện/hỏi tiếp hồ sơ; bổ sung xe, ngân sách hoặc cách mua phù hợp được ghép với câu gốc rồi qua parser/planner/validator lại. Với `−20 km/h` và lời sửa rõ “dưới 20”, thay riêng số có dấu bằng điều kiện được người dùng xác nhận, giữ nguyên câu gốc trong pending trước khi sửa; không dùng abs(). Câu chưa có xe hỏi tiếp. Executor cũ chưa hỗ trợ lọc tốc độ nên sau xác minh vẫn trả `needs_info`; việc thực thi thuộc phần 09.
4. Không cho FAQ hit thay việc kiểm lại lời bổ sung. Mọi lượt tiếp tục pending chặn cả ghi FAQ mới lẫn thay đáp án FAQ sau compose. Raw pending không nằm trong SQLite hoặc faq_view. Không sửa nguồn Data v4, `.env`, FAQ thật hoặc tạo nhánh/commit.
5. **Test đầu:** Python bundled `C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`, với `PYTHONUTF8=1`, TEMP/TMP trỏ `chat_cli_lab/tests`, lệnh `-m unittest discover -s chat_cli_lab/tests -p test_clarification_session.py -v`: **7 đạt, 1 lỗi trong 8 test**. Thu nhập + “trả góp” đã ghép nhưng adapter phần 07 vẫn gán profile. Sửa adapter để lời chọn cách mua kết thúc nhánh chỉ cập nhật hồ sơ.
6. **Tự phản biện:** bổ sung ca ngân sách và câu trả lời ngắn sau TTL. Lượt test tiếp **9 đạt, 1 lỗi trong 10 test**: regex nhận câu hỏi mới bắt substring `sac` trong `ngan sach`, làm mất pending ngân sách. Sửa `gia/sac` thành từ nguyên vẹn; chạy lại **10/10 OK**. Kiểm thêm dữ kiện model bịa sau ghép: frame sai phải dừng, compose 0 call, FAQ 0 row; bổ sung test offline mua xe → ngân sách để kiểm cùng lớp session trong chế độ offline.
7. **Test cuối sau thay đổi code cuối:** cùng lệnh/env ở bước 5 → **12/12 OK**. Bao phủ hai/ba lượt, sửa dấu tốc độ, vai trò thu nhập và cách mua, thiếu ngân sách, reset, hủy, hai đáp án không liên quan, câu hỏi mới, TTL, frame sai, offline và SQLite/Markdown tách biệt. Test dùng fake Jev/planner/compose; không gọi API live. Không chạy CLI chung/acceptance theo yêu cầu mới của người dùng.

## Đối chiếu yêu cầu

- Hỏi làm rõ, giữ câu gốc/dữ kiện xác nhận/điểm thiếu trong phiên: đạt theo code và test.
- Lời bổ sung ngắn đi qua QueryFrame mới và validator trước tra cứu: đạt qua test xe/ngân sách/cách mua; frame xe bịa bị chặn.
- Reset, hủy, câu hỏi mới và hết hiệu lực tránh ghép câu cũ: đạt theo test. Lời đáp không nhận diện được hỏi lại, hết hiệu lực sau hai lần.
- SQLite và FAQ Markdown không chứa câu cá nhân/làm rõ: đạt với database tạm cùng view thực, ngoài kiểm FAQ RAM ở các chuỗi khác.

## Giới hạn và bàn giao

Nhận lời bổ sung hiện dựa trên tín hiệu code đã kiểm: xe, ngân sách, cách mua và toán tử tốc độ. Diễn đạt ngoài các tín hiệu này có thể cần người dùng gửi lại câu đầy đủ; chưa chứng minh hiểu ngữ nghĩa mọi lời đáp. TTL 10 phút là quyết định triển khai, chưa hiệu chuẩn qua người dùng. Lọc tốc độ sau làm rõ vẫn chưa có executor tương ứng. Test chung và API live phần 08 chưa chạy; không suy kết quả hồi quy chung từ 12 test riêng.

**File sửa/tạo:** `clarification.py`, `logic.py`, `planner.py`, `tests/test_clarification_session.py`, `DATA_CONTRACT.md`, `spec/08_clarification_session.md`, `task/08_clarification_session.md`, `description/08_clarification_session.md`, `AGENT.md`, `../WORK_STATUS.md`. Dừng trước phần 09.
