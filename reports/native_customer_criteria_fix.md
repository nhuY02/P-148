# Sửa lỗi kiểm chứng số thuộc tiêu chí khách

Đã triển khai `TurnEvidence`: dữ kiện user (ngân sách/quãng đường), tham số thực thi đã validate và facts sản phẩm được giữ riêng. Chỉ các cụm tiêu chí rõ nghĩa khớp dữ kiện user được miễn kiểm tra như số sản phẩm. Không đưa toàn bộ câu user hoặc tool arguments vào tập facts giá xe.

Đã thêm repair hướng dẫn theo loại evidence, danh sách giá fallback đã xác minh và `budget_mode=near` cho yêu cầu tầm/khoảng ngân sách. Mặc định legacy `max` không đổi.

Kiểm chứng: 72 tests liên quan đạt, không có provider attempt trong pytest; Ruff cho module/test mới đạt. Test bao gồm trường hợp nhắc ngân sách 30 triệu được phép nhưng khẳng định xe giá 30 triệu không có nguồn vẫn bị chặn, kể cả khi hai câu nằm cùng dòng; tool arguments hoặc input metadata không thể tự cấp bằng chứng giá.

Provider thật:

- “Có mẫu xe nào màu đỏ tầm 30 củ không?”: completed, verifier=True, repair=0.
- “Có mẫu xe nào màu đỏ tầm 30 triệu không?”: completed, verifier=True, repair=0.
- “Học sinh đi 15 km/ngày, ngân sách 13 triệu, gợi ý xe?”: sau bổ sung cấu trúc tiêu chí kết hợp, chạy lại completed, verifier=True, repair=0.
- Hội thoại nối tiếp sau khi hỏi xe giá rẻ và chống nước: trả partial_verified với ba giá có nguồn; phần diễn giải của model chưa qua verifier nên không được hiển thị.

Trace lần đầu nằm trong `native_customer_criteria_fix.json`; lần kiểm tra lại nằm trong `native_customer_criteria_recheck.json`. Lần đầu ca học sinh phải dùng partial fallback vì cấu trúc “ngân sách ... và đi ...”; đã bổ sung kiểm tra có phạm vi cho cấu trúc này rồi replay cả hai draft cũ đạt và chạy lại live đạt. Không sửa hoặc ghi đè kết quả lịch sử để giả tất cả các lần đều thành công.

Giới hạn: bộ nhận diện cụm tiêu chí là cấu trúc ngôn ngữ có giới hạn, không phải semantic verifier hoàn chỉnh. Ngữ cảnh cũ hoặc khẳng định sản phẩm không có evidence hiện tại vẫn có thể bị chặn; khi có danh sách giá hợp lệ, trả phần xác minh được. Chưa chạy lại toàn bộ benchmark 164 ca sau thay đổi này.
