# Data v4 — bổ sung 9 mẫu VinFast (09/10/2026)

Bảo toàn 10 bản ghi cũ, thêm 9 bản ghi theo schema gốc; thêm 63 tài liệu RAG tương ứng, 63 chunk mới, nguồn và năng lượng ước tính. Tài liệu Word là nguồn thứ cấp do AI soạn, không phải tài liệu chính thức của VinFast.

| Mẫu | Giá niêm yết chính (VNĐ) | Tốc độ (km/h) | Tầm chạy tiêu chuẩn (km) | Nguồn |
|---|---:|---:|---|---|
| Vero X | 34,900,000 | 70 | 1 pin: 134 / 2 pin: 262 | https://vinfastauto.com/vn_vi/xe-may-dien-verox |
| Evo Grand Premia | 27,900,000 | 70 | 1 pin: chưa xác nhận / 2 pin: 262 | https://vinfastauto.com/vn_vi/xe-may-dien-evo-grand-premia |
| Evo Grand | 22,500,000 | 70 | 1 pin: 134 / 2 pin: 262 | https://vinfastauto.com/vn_vi/xe-may-dien-evo-grand |
| Amio | 11,600,000 | 30 | 1 pin: 65 | https://vinfastauto.com/vn_vi/xe-may-dien-vinfast-amio |
| Amio S | 11,600,000 | 25 | 1 pin: 65 | https://vinfastauto.com/vn_vi/xe-may-dien-vinfast-amio-s |
| Flazz | 14,200,000 | 39 | 1 pin: 70 / 2 pin: 135 | https://vinfastauto.com/vn_vi/xe-may-dien-flazz |
| Evo Lite | 14,300,000 | 49 | 1 pin: chưa xác nhận / 2 pin: 165 | https://vinfastauto.com/vn_vi/xe-may-dien-evo-lite |
| Evo Grand Lite | 16,500,000 | 48 | 1 pin: 70 / 2 pin: 198 | https://vinfastauto.com/vn_vi/xe-may-dien-evo-grand-lite |
| Evo Lite Neo | 14,400,000 | 49 | 1 pin: 78 | https://vinfastauto.com/vn_vi/xe-may-dien-evo-lite-neo |

**Lưu ý quan trọng**

- Vero X: menu giá 34,9 triệu trong khi trang chi tiết làm tròn 35 triệu; xác minh giá khi bán.
- Evo Lite: 14,3 triệu là cấu hình thuê pin, giá 18,9 triệu kèm pin dựa theo Word tháng 07/2026; cần xác minh biểu giá kèm pin còn hiệu lực.
- Evo Grand Lite: pin chính 1,2 kWh, pin phụ tùy chọn **2,4 kWh** (tổng 3,6 kWh theo cộng dung lượng), nguồn trang VinFast, thay cho đoạn Word ghi sai mỗi pin 1,2 kWh.
- Evo Lite Neo: 5 ắc quy chì 12 V–21 Ah; bảo hành chính xác theo FAQ riêng: xe 3 năm, ắc quy 1 năm.
- Các thuộc tính chưa xác minh để `null`/`unknown`, không suy diễn không hỗ trợ. Trạng thái RAG `not_ingested`: cần tái lập index embeddings trước khi Agent truy vấn.
- Các thông số quãng đường có điều kiện kiểm thử; không coi phạm vi 2 pin là 1 pin. Giá chỉ là ảnh chụp thời điểm 09/10/2026.

Nguồn FAQ Evo Lite Neo: https://vinfastauto.com/vn_vi/cau-hoi-thuong-gap/cau-hoi-xe-may-dien/san-pham/evo-lite-neo

## Ảnh

Không tải được file ảnh từ máy chủ ảnh trong môi trường hiện tại. Đã bổ sung `image_motorbike/official_image_urls_new_9.json` với 9 URL chính chủ VinFast để frontend/crawler tải khi có mạng; 10 thư mục ảnh xe cũ được giữ nguyên.

## Kỹ thuật

- Bản ghi `Evo Grand Lite` cấu hình 2 pin có `battery_capacity_each_kwh=null` do 2 viên không đồng dung lượng; trường bổ sung `battery_capacity_breakdown_kwh` chứa 1,2+2,4 và `total_energy_kwh=3,6`.
- Các quãng đường 1 pin không được VinFast công bố riêng sẽ không tự suy từ 2 pin.
- Trường hợp giấy phép lái xe cần áp dụng thêm tuổi người điều khiển theo luật; không suy từ phân khúc do marketing.
