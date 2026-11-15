# UX-018 — Câu chữ dễ hiểu

- Trạng thái: hoàn tất và kiểm chứng local.
- Yêu cầu: thay thuật ngữ kỹ thuật trong UI và câu trả lời bot bằng lời người dùng thông thường hiểu được.
- Phạm vi: câu trả lời có sẵn, hướng dẫn sinh câu trả lời, thông báo tiến trình/lỗi, nguồn thông tin/giả định và tên lựa chọn xe.
- Quyết định: catalog → danh mục xe; giá catalog → giá tham khảo trong danh mục xe; snapshot → thông tin đã xác minh; lỗi token/Bearer → hướng dẫn đăng nhập/tải lại. Giữ API keys, tên hàm, đường dẫn, thông số/đơn vị xe và link nguồn.
- Nghiệm thu: không đổi phép tính/giới hạn/phân quyền; UI/bot giữ đủ ý nghĩa và nguồn; lỗi mạng/đầu vào/phiên có hướng xử lý dễ hiểu. Kiểm tra source và render các màn hình liên quan, chạy các kiểm tra phù hợp.

## Hoàn tất local — 2026-10-19
- Đã thay catalog/snapshot/API/Bearer/token và tiến trình LLM/Jev bằng lời hướng dẫn thông dụng ở UI, câu trả lời dựng sẵn và hướng dẫn sinh câu trả lời.
- Chọn xe Chi phí hiển thị 1 pin/2 pin; tên trường giả định/nguồn và nhóm xe không hiện mã nội bộ. Nhật ký quản trị có nhãn tiếng Việt. Giữ giá, thông số, URL nguồn và xử lý trạng thái/lỗi.
- 72 FE tests, typecheck, build 24 routes đạt; 276 BE tests đạt. Vòng kiểm mở rộng có một lỗi có sẵn ở nhận diện ngân sách req04-money; đã tái hiện với graph.py từ HEAD chỉ trong bộ nhớ, không sửa luồng đó. Xem docs/plain-language.md ở gốc project.
- Browser desktop/mobile đạt; ảnh reports/plain-language-*.png; không gọi AI/ghi hồ sơ thật. Backend local đã restart/health ok; chưa cập nhật EC2.

