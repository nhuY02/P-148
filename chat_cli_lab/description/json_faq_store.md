# FAQ JSON làm nguồn lưu chính

## Mục tiêu

Cho phép xem và chỉnh FAQ bằng JSON; CLI phải nạp lại những chỉnh sửa đó ở lần khởi động sau. Phạm vi là kho FAQ của `chat_cli_lab`, không đổi Data v4 hay JSON lịch sử phiên.

## Thực hiện

- `main.py` mặc định chọn `state/faq.json`.
- `FAQStore` với đường dẫn `.json` nạp FAQ và alias vào SQLite trong RAM để giữ các truy vấn hiện có; JSON được ghi nguyên tử sau thay đổi. Không tạo file SQLite bền vững ở chế độ này.
- JSON là nguồn chuẩn. `faq_view.md` chỉ để đọc nhanh. Chỉnh JSON khi CLI đã đóng, rồi mở CLI lại để nạp thay đổi.
- Đường dẫn `.sqlite3` tường minh vẫn giữ tương thích cho các script và bộ kiểm thử cũ; CLI mặc định không dùng đường dẫn đó.
- Cập nhật README, hướng dẫn chạy live và quy tắc test để chỉ rõ `state/faq.json` là FAQ bền vững.

## Kiểm tra lần đầu và tự phản biện

- `test_storage_view.py`: 1/1 đạt.
- `test_context_data.py`: 21/21 đạt sau khi thay kiểm tra cũ vốn yêu cầu `.json` phải chứa SQLite bằng kiểm tra JSON là nguồn chuẩn, sửa tay rồi nạp lại.
- Lượt full đầu: 442 test, 5 lỗi do đổi backend khiến các test tương thích SQLite cũ không còn nhận ra file SQLite.
- Phản biện: các script legacy có thể truyền `.sqlite3` trực tiếp. Giữ hành vi SQLite chỉ cho đường dẫn `.sqlite3` tường minh; đường dẫn `.json` và CLI mặc định là JSON. Thêm kiểm tra file JSON không tạo SQLite và chỉnh sửa JSON được nạp ở lần mở sau.

## Kiểm tra cuối

- Lệnh: `python -m unittest discover -s tests` bằng Python workspace runtime, với `TEMP`/`TMP` trong `tests/.tmp`.
- Kết quả: 442/442 đạt, 0 lỗi.
- Khởi tạo kho từ bản sao tạm của `state/faq.json`: đọc 12 dòng FAQ và không tạo `faq.sqlite3`. File JSON thật chỉ được đọc, không bị sửa trong kiểm tra.
- Giới hạn: sửa JSON trong lúc CLI còn chạy chưa cập nhật phiên bản trong RAM; đóng/mở lại CLI sau khi chỉnh tay. Các trường nguồn, điều kiện và metadata xác minh vẫn cần được giữ để FAQ vượt các kiểm tra an toàn khi sử dụng.

## File thay đổi

- `storage.py`, `main.py`, `tests/test_context_data.py`, `README.md`, `CAU_HOI_TEST_LIVE.md`, `AGENT.md`, `description/json_faq_store.md`, `WORK_STATUS.md`.
