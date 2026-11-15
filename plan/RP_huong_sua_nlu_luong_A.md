# Phân tích nguyên nhân và hướng sửa logic hiểu ý định (Luồng A)

> Nhiệm vụ cho AI: đọc phân tích dưới đây, đối chiếu với code thật (`app/graph.py`, `app/nlu/*`, `app/executor.py`, `app/tools/catalog.py`, `eval/cases.jsonl`, `src/agent/response/faq.py`), rồi thực hiện phần "Cách sửa" theo thứ tự ưu tiên. Mỗi bước sửa xong phải chạy lại bộ câu test biến tấu và báo kết quả thật (intent, slot, node đã đi qua, câu trả lời). Chỗ nào phân tích không khớp code thật thì nói rõ, không làm theo máy móc.

Nguyên nhân chính nằm ở thứ tự xử lý và cách lưu slot của luồng A. Phần tiết kiệm chi phí chỉ là nguyên nhân phụ.

## Nguyên nhân gốc

**1. Rule chạy trước và chặn luôn (`graph.py` L356-358).**
`route(text)` là regex/keyword. Nếu khớp, hệ thống trả kết quả ngay và không bao giờ hỏi Jev hay GPT. Câu biến tấu chỉ có hai kết cục:
- Vô tình dính một keyword, bị gán sai intent mà không ai kiểm tra lại.
- Không dính keyword nào, rơi xuống Jev, và nếu confidence dưới 0.6 thì thành `unclear`.

Danh sách như `"co", "co chu", "vang"` hay `"xe khac", "mau khac"` cũng là khuôn cứng cùng loại.

**2. Slot không có chỗ chứa ý kiến chủ quan.**
Slot chỉ có `user_type`, `budget`, `daily_km` (bitmask 3 bit) và vài key kỹ thuật. "Nữ tính" không thuộc slot nào nên bị bỏ rơi. Gate của `recommend_vehicle` chỉ nhìn bitmask: thiếu bit nào thì hỏi bit đó, bất kể người dùng vừa nói gì. Đó là lý do xuất hiện vòng lẩn quẩn, vì câu trả lời của người dùng không làm thay đổi trạng thái nên gate lặp lại cùng một câu hỏi.

**3. Executor không nhìn thấy câu của người dùng.**
Executor chỉ nhận intent + evidence JSON, không nhận raw message. Nên dù intent đúng, "nữ tính" cũng không thể ảnh hưởng đến cách `search_vehicles` xếp hạng hay cách trả lời. Đây là lý do cá nhân hóa gần như bất khả thi với kiến trúc hiện tại.

**4. Không có intent ngoài phạm vi.**
Mọi câu rule/Jev/GPT không hiểu đều nhận cùng một câu hỏi lại ("Bạn muốn tư vấn chọn xe, hỏi thông tin mẫu xe hay tìm cửa hàng?"). Hệ thống không phân biệt được "ngoài phạm vi" với "mơ hồ". Đề bài lại yêu cầu xử lý câu ngoài phạm vi.

**5. Few-shot cho GPT fallback lấy 26 dòng đầu của `eval/cases.jsonl`.**
Đó là các dòng đầu file, không được chọn cho đa dạng hay theo độ gần với câu đang hỏi. Nếu thiếu file thì không có ví dụ nào.

**6. Chi phí.**
Khi hết ngân sách (20 call hoặc $0.25), Jev và GPT bị tắt và hệ thống chỉ còn rule. Cơ chế này hợp lý. Chỗ gây hại là rule-first chứ không phải budget.

## Cách sửa, theo thứ tự ưu tiên

1. **Đảo vai trò của rule.** Rule chỉ nên chặn các ca chắc chắn: nút bấm, "có/ok" khi đang có `pending_clarification`, câu chỉ có số. Mọi câu còn lại để LLM bóc ý định và slot. Hoặc cho rule chỉ đưa gợi ý vào prompt của classifier, không quyết định thay nó.
2. **Thêm slot mềm `preferences`** (danh sách tag tự do, ví dụ `["nữ tính", "nhẹ", "dễ dắt"]`) do LLM trích. Slot này dùng để xếp hạng trong `search_vehicles` và không tham gia bitmask. Catalog cần có tag tương ứng (dáng, màu, trọng lượng, chiều cao yên).
3. **Cho executor nhận câu gốc của người dùng và `preferences`**, không chỉ evidence. Verifier vẫn kiểm tra số như hiện tại nên không mất an toàn thông số.
4. **Sửa gate:** mỗi lượt hỏi tối đa 1 slot. Đã hỏi 2 lần mà vẫn thiếu thì đề xuất luôn kèm giả định rõ. `recommend_vehicle` với câu như "tư vấn vài mẫu xe điện nữ tính" nên ra gợi ý ngay.
5. **Thêm 2 intent mới** vào schema của Jev/GPT là `out_of_scope` và `chitchat` (xin chào, "ny ăn gì"), mỗi loại có câu trả lời riêng. Riêng câu liên quan xe nhưng chưa có dữ liệu thì nói thẳng là chưa có thông tin và đề nghị chuyển nhân viên.
6. **Chọn few-shot động:** từ `cases.jsonl` lấy các ví dụ gần nhất với câu hiện tại (embedding), thay vì 26 dòng đầu. Muốn vậy `cases.jsonl` cần có nhiều biến thể cho mỗi intent (đồng nghĩa, nói tắt, thiếu dấu, câu mang tính cá nhân hóa).

Ngoài ra, khi ghép luồng B, FAQ của nó cũng là regex không dấu (`faq.py`), nên sẽ mang đúng vấn đề này vào. Nên đặt FAQ sau bước bóc ý định, và dùng nó như một tool khi intent là hỏi đáp chính sách.
