**Sau cleanup17:** test_target_behavior và phần kiểm labels trong test_invariants dùng CompatibilityChatLab từ tests/compatibility_fixtures.py cho fixtures lịch sử; đây không phải đường production CLI. Các kiểm FAQ dùng planner/store hiện hành và bộ unit/planner/executor/tool/cleanup kiểm lớp production riêng. Runner live dùng lớp logic.ChatLab hiện hành. Nội dung dưới là mô tả bộ golden ban đầu.

# Bộ kiểm thử luồng chat P-148 CLI

Bộ này nằm riêng trong `chat_cli_lab/acceptance/` và **chỉ thêm test**, chưa sửa luồng trả lời, parser, Jev, FAQ hay Data v4. Các ca đỏ là yêu cầu hành vi cần đạt sau khi cải thiện, không phải lỗi cài test. Mỗi ca live dùng SQLite `:memory:` để không làm bẩn FAQ đang dùng.

## Phạm vi và kết quả mong đợi

`golden_cases.py` ghi từng câu hỏi, nhãn ý định, các điều kiện có thể đổi đáp án, cụm phải/cấm xuất hiện, trạng thái câu trả lời, nguồn bắt buộc và lý do. Số liệu và mã nguồn đối chiếu Data v4 tại 2026-10-10; khi catalog đổi, đối chiếu lại nguồn rồi mới sửa kỳ vọng. Giá mặc định phải nói rõ gồm/chưa gồm pin; giá ở Hà Nội không thể suy từ giá catalog chung. 4,5 giờ là **sạc tiêu chuẩn** của Amio S2; catalog chưa xác minh thời gian/hỗ trợ sạc nhanh. Không suy 2 pin Amio S2 thành 130 km hoặc suy `null` thành “không hỗ trợ”.

Nhóm test gồm: giá/loại giá/địa phương; sạc tiêu chuẩn so với sạc nhanh; số pin và tầm hoạt động; so sánh nhiều xe; nhiều ý trong một câu; viết tắt, thiếu dấu, sai chính tả; phủ định và câu hỏi dẫn dắt; an toàn và trích nguồn; hồ sơ học sinh/gợi ý xe/mua xe; câu thiếu xe; ngữ cảnh nhiều lượt; FAQ trùng/khác điều kiện, TTL 30 ngày, catalog đổi; dữ liệu cá nhân, lỗi provider, câu rỗng/quá dài và chống chỉ dẫn giả trong câu hỏi.

## Chạy trên PowerShell

Tại `C:\Users\DELL\Desktop\VinUni\P-148`:

```powershell
$env:PYTHONUTF8='1'
py -3 -m unittest discover -s chat_cli_lab\tests -p 'test_*.py' -v
py -3 -m unittest discover -s chat_cli_lab\acceptance -p 'test_*.py' -v
```

Bộ gốc kiểm hiện trạng; bộ acceptance kiểm đích mong muốn. `test_target_behavior.py` cấp nhãn Jev bằng fake để cô lập các bước sau Jev, nên ca pass ở đó **không chứng minh Jev live nhận đúng ý**. `test_invariants.py` kiểm chuỗi hội thoại/FAQ/giới hạn đầu vào. Test `query_frame_has_answer_changing_facets` đòi các slot làm đổi đáp án phải được trích trước khi truy xuất.

Để chạy model thật, cần cấu hình `.env` của CLI như trước. Runner không đọc hoặc in khóa; `main.py` tự nạp cấu hình. Mỗi câu là một process/FAQ riêng; lệnh này **không** kiểm cache nhiều lượt (đã có test offline cho chuỗi nhiều lượt):

```powershell
py -3 chat_cli_lab\acceptance\run_live.py --case price_amio --case charge_fast_missing --case price_two_vehicles
py -3 chat_cli_lab\acceptance\run_live.py                # nhóm live_core
py -3 chat_cli_lab\acceptance\run_live.py --all          # toàn bộ, tốn nhiều lượt API
```

Có thể thêm `--timeout 70` hoặc `--max-seconds 15` để đặt giới hạn thời gian **theo môi trường của bạn**. Runner in thời gian từng câu. Chưa có cổng kiểm chi phí token đầy đủ vì CLI hiện không xuất usage của model viết trong kết quả; số API call được kiểm bằng fake provider. Không đặt ngưỡng tốc độ/giá tự nghĩ trước khi có ngân sách và benchmark thực.

## Tiêu chí trước khi ghép vào app

- Toàn bộ acceptance offline và `live_core` đạt. Một câu không đủ dữ liệu phải nói rõ thiếu dữ liệu, không dùng thông số gần giống để trả lời.
- Không mất `charge_type`, `vehicles`, `location`, `price_type`, `battery_count`, phủ định và hồ sơ người dùng trước bước lấy dữ liệu/FAQ.
- Mỗi khẳng định thực tế phải có nguồn đúng xe, đúng điều kiện; không trích đoạn không liên quan để tạo vẻ có chứng cứ.
- FAQ dùng chung chỉ nhận đáp án đủ chứng cứ; điều kiện khác nhau không dùng chung khóa. Dữ liệu cá nhân/hồ sơ gợi ý giữ trong phiên. Mục tự tạo hết hạn sau 30 ngày không được hỏi lại.
- Live Jev phải chạy mỗi lượt, kể cả lượt có FAQ; nếu nhãn/điều kiện không chắc, hỏi lại. Không tạo đơn mua thật từ CLI thử nghiệm.

## Kết quả ghi nhận 2026-10-10

Sau khi sửa logic mà **không chỉnh golden case hoặc assertion**: bộ gốc 12/12 đạt, acceptance offline 62/62 đạt, golden live 37/37 đạt. Các ca live chạy riêng từng process với FAQ `:memory:`. Thử thêm 57 câu phát sinh trên 19 xe đang bán, kiểm không mượn xe cũ khi tên xe ngoài catalog, kiểm khả năng đọc field mới trong catalog và tự dọn FAQ quá hạn. Kết quả này chứng minh các trường hợp đã kiểm; chưa chứng minh mọi cách diễn đạt hoặc mọi chính sách thực tế đều có nguồn trong Data v4.
