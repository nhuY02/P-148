# US-006 — so sánh chi phí

- **Điều chỉnh UI 2026-10-19:** ô chọn mẫu/cấu hình giữ tên trên một dòng, hiện dấu ba chấm khi thiếu chỗ; có tên đầy đủ khi hover/mở danh sách. Không tăng chiều cao theo tên dài, không che mũi tên; giữ thao tác bàn phím và responsive.

## Bổ sung chat 2026-10-16

- Dùng chung calculate_operating_cost với trang Chi phí. Hai cơ sở xe xăng: tiêu hao/chi phí thực tế khách cung cấp hoặc giả định tham khảo được khách chọn; không có catalog xe xăng nên không tự gán tiêu hao cho mẫu xe cụ thể.
- Tool thu thập theo lượt, giữ model/cấu hình, quãng đường, cách sạc và giả định trong energy_draft. Hỏi một phần thiếu mỗi lượt. Không dùng LLM tính số hoặc xem model arguments là dữ kiện khách đã xác nhận.
- Snapshot giá cũ không được gọi là giá hiện hành; chỉ dùng khi khách chọn kịch bản giá tham chiếu. Nếu không, hỏi giá xăng/điện khách áp dụng. Mức tiêu hao tham khảo phải ghi rõ giả định dự án, không phải số đo của xe khách.
- Có thể dùng tiền xăng + quãng đường đo được làm chi phí xăng/km, không cần đoán loại xe hoặc mức tiêu hao/lít.
- Trả tiền năng lượng/km, /tháng và chênh lệch có thể dương/âm/0; không kết luận tổng chi phí sở hữu. Luôn nêu pin, nguồn/giả định và cảnh báo thực tế.
- Khi tool đã trả câu hỏi/kết quả hợp lệ, dùng nội dung deterministic; không bắt model gọi thêm để rồi mất kết quả vì provider lỗi. Provider errors có mã nguyên nhân an toàn, không in secret/body.
- Kiểm offline câu Vero X nguyên văn, hội thoại nhiều lượt, không bịa thông số Vision, snapshot, lỗi tool/provider, so sánh điện/điện không đổi; không tạo đơn/lead.
- **Kiểm chứng:** 237 backend tests đạt (external_provider_attempts=0), 37 frontend tests đạt; model thật local hoàn tất luồng 5 lượt từ câu Vero X đến ước tính có nguồn/giả định. Backend Docker local đã nạp bản cuối; EC2 chưa triển khai.

- **Mục tiêu:** khách hiểu chênh lệch năng lượng xe điện/xăng theo hành trình của mình.
- **Việc frontend:** nhận km/ngày, ngày/tháng, bối cảnh sạc từ chat, giá điện khách áp dụng tại nơi sạc, giá xăng và mức tiêu hao; dùng code/tool tính chi phí/km và/tháng; hiện giả định và nhãn ước tính. Không tự gán biểu giá riêng cho từng nơi sạc khi chưa có nguồn.
- **Bố cục:** tiêu đề giữa, đầu vào ở trái và kết quả ở phải; khoản tiết kiệm nằm trên dải xanh lớn theo công cụ VinFast. Không sao chép khuyến mãi/giá xăng thực tế vào giả định demo.
- **Nghiệm thu:** nơi sạc truyền từ chat hiện rõ trên trang chi phí; khách có thể đổi nơi sạc và nhập giá điện tương ứng; đầu vào thiếu/âm/ngoài miền được chặn; đổi giả định cập nhật kết quả; không dùng LLM làm máy tính.
- **Phụ thuộc:** công thức và giả định được team chốt.
- **Nhãn hành động 2026-10-13:** nút gửi phép tính ở trang chi phí và trả góp dùng nhãn “Ước tính chi phí”, không lộ chi tiết triển khai “qua backend”.
