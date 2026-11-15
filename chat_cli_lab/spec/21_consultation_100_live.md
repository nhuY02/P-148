# 21 — Đánh giá tư vấn xe trên 100 câu live

## Mục tiêu

Đáp ứng yêu cầu tư vấn theo nhu cầu đi học/đi làm/chở hàng, ngân sách, km/ngày; giải thích pin và tầm hoạt động thực tế; so chi phí với xe xăng; đề xuất màu/phiên bản; trả góp và bước mua hàng. Dùng 100 câu cùng đáp án kỳ vọng theo nghĩa để đo đường Jev → chọn dữ liệu → Writer, bỏ FAQ trong trang thử.

## Ràng buộc

- Đáp án kỳ vọng là **benchmark**, không phải bảng tra được runtime dùng để trả lời. Không đưa câu, đáp án hay ID benchmark vào prompt hoặc nhánh `if` production.
- Mọi khẳng định về mẫu xe phải gắn đúng trường, cấu hình và nguồn Data v4. Không suy `unknown` thành `false`; tầm hoạt động công bố không phải cam kết thực tế.
- Thiếu giá xăng, giá điện, ưu đãi trả góp, tồn kho, tọa độ cửa hàng, điều khoản đặt cọc thì nói thiếu hoặc hỏi dữ liệu đầu vào. Không tạo giao dịch thật.
- Kết quả live ghi riêng lỗi Jev, truy xuất, Writer, thiếu dữ liệu, thiếu tính năng và provider. Chỉ sửa lỗi được tái hiện; kiểm lại ca hỏng sau sửa.
- Khi nguồn không chứng minh trực tiếp một claim/xếp hạng, vẫn có thể trả các đoạn **thực sự liên quan** với nhãn chưa đủ chứng cứ. Phần liên quan không được biến thành khẳng định về mẫu xe, cấu hình hoặc độ an toàn tuyệt đối; không lưu thành FAQ trực tiếp. Nếu AI chọn `none`, chỉ tìm bổ sung đoạn trong Data v4 có cụm nội dung khớp câu hỏi và nguồn đúng phạm vi.

## Đầu ra

`benchmark/consultation_100_cases.json`, log live có 100 kết quả thực và báo cáo phân tích. Sửa runtime theo nguyên nhân chung, không fix cứng theo từng câu. Tài liệu Data v4 và FAQ bền vững chỉ đọc.
