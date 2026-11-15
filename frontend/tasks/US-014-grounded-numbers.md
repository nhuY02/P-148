# US-014 — chặn số liệu không có căn cứ

- **Mục tiêu:** số liệu trình bày cho khách truy được catalog hoặc tool.
- **Việc frontend:** chỉ render thông số khi payload có bản ghi nguồn/nhãn minh họa hợp lệ; báo thiếu căn cứ thay vì điền số dự phòng.
- **Nghiệm thu:** dữ liệu thiếu nguồn không xuất hiện như thông số đã xác minh.
- **Phụ thuộc:** backend kiểm soát dữ liệu và quyền tool; frontend chỉ là lớp hiển thị bổ sung.

## Bổ sung 2026-10-16 — nguồn trong câu tư vấn

- Giữ nguyên văn bản tư vấn từ backend, không loại bỏ dòng có VND/km/URL khi đã có thẻ xe.
- Hiển thị source title và HTTP(S) URL backend đã đối chiếu catalog/source registry qua khối Nguồn hiện có. Nguồn nội bộ không có URL hiển thị nhãn, không giả link chính thức.
- Kiểm tra adapter giữ số liệu/link, lọc URL nguy hiểm, typecheck và build.
