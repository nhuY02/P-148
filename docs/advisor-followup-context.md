# Giữ đúng nội dung khi khách đổi mẫu xe trong câu hỏi nối tiếp

Ngày 19/10/2026: bổ sung `native_memory.read_topic` cho các tác vụ đọc đã hoàn tất
và vượt kiểm tra số liệu/nguồn. Ghi loại tác vụ, đối tượng, trường đã hỏi, cấu hình
và cách tính giá; không ghi thêm câu hỏi, thông tin liên hệ hoặc giá vào bộ nhớ này.

## Cách xử lý

- Lưu từ kết quả tra cứu thực thi, không từ lời tự tóm tắt của mô hình. Một nhóm
  có một mẫu vẫn được nhớ là tác vụ liệt kê nhóm, không biến thành hỏi một mẫu.
- Scope và vòng tư vấn nhận `active_read_topic` cùng lịch sử. AI giải ý hỏi tiếp
  theo ngữ nghĩa: giữ tác vụ và trường khi chỉ đổi đối tượng; yêu cầu mới rõ ràng
  được ưu tiên. Không có nhánh theo Kinet/Evo/Amio hoặc danh sách câu nối tiếp.
- Các câu hỏi giá/thông số FAQ được hỗ trợ cũng ghi ngữ cảnh; FAQ khác xóa tác vụ
  đọc cũ. Tác vụ mới ngoài đọc, từ chối phạm vi hoặc lỗi tra cứu xóa ngữ cảnh đọc
  để không kích hoạt lại một nhiệm vụ cũ như thể vừa thành công.
- Nhớ trường khách yêu cầu, không các trường hệ thống tự bổ sung trong bộ thông
  số pin/sạc. Khi đổi xe, không kế thừa cấu hình pin không được khách chỉ định.
- Nếu chưa rõ: hỏi tiếp theo chủ đề đang đọc thay vì dùng câu hỏi chung. Giữ
  ngữ cảnh thêm một lần hỏi rõ; nếu tiếp tục không rõ thì bỏ ngữ cảnh đọc cũ.
- Phiên cũ chưa có cấu trúc này nhận thêm `previous_read_task` từ mã kết thúc
  của lượt tra cứu trước. Chỉ cung cấp loại tác vụ, không tự dựng thông số hoặc
  trường đã hỏi; AI dùng lịch sử để hiểu phần còn thiếu.
- Phiên mới không kế thừa tác vụ của phiên khác. Bản nháp và quy trình xác nhận
  tài chính hiện có được giữ; `read_topic` không thể mang loại tác vụ ghi dữ liệu.
- Cơ chế vẫn dùng mô hình để hiểu ngữ nghĩa, không bảo đảm mọi câu tự nhiên đều
  được giải đúng. Chỉ dẫn về phạm vi được kiểm tra ở mọi lượt, không bị bỏ qua.

Trong khi kiểm tra chuyển từ liệt kê sang hỏi sạc Amio, phát hiện bộ xác minh
đọc `1.024 kWh` thành `1024`. Đã giữ ngữ cảnh đơn vị kWh khi phân tích số thập
phân; có kiểm tra chấp nhận đúng 1.024 và từ chối nguồn sai 1024, đồng thời giữ
cách đọc dấu phân cách hàng nghìn cho số tiền VND.

## Kiểm tra

Bộ hồi quy 362 kiểm tra đạt, không gọi nhà cung cấp AI trong kiểm tra offline;
có một cảnh báo sẵn về tên hằng HTTP 422 của Starlette. Sau bổ sung hỗ trợ phiên
cũ, 50 kiểm tra ngữ cảnh/phạm vi/nhóm xe đạt. Bài mới gồm chuyển tác vụ, đổi mẫu,
không mang cấu hình hai pin sang xe khác, hỏi rõ, xóa ngữ cảnh cũ, serialize state,
FAQ và giữ bản nháp. File: `tests/test_advisor_followup_context.py`.

17/17 lượt AI thật trong năm chuỗi hội thoại tổng hợp đạt:

- Kinet → “Evo thì sao em?” → “Amio thì sao em?”, lặp ba chuỗi độc lập.
- Hỏi giá Kinet → cùng câu hỏi nối tiếp về Evo → Amio, vẫn chỉ tra giá.
- Liệt kê Evo → hỏi sạc Amio → đổi sang Kyo bằng cách diễn đạt khác → hỏi giá
  Evo → hỏi tiếp Amio; đổi đúng tác vụ và trường thông tin.

Một lượt bổ sung mô phỏng phiên cũ (chưa có `read_topic`) sau liệt kê Kinet:
“Evo thì sao em?” cũng trả đủ bảy thẻ Evo và xác minh thành công.
Các lượt dùng hội thoại trong bộ nhớ, không ghi hội thoại hoặc hồ sơ vào DB.
Báo cáo chuỗi mới: `reports/advisor-followup-2026-10-19.json`.

Backend local đã khởi động lại; `/health` trả `ok`. Chưa triển khai lên EC2.
