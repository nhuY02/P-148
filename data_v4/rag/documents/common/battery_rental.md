# Thuê pin

## THÔNG TIN NGUỒN

Policy `battery_rental_2026` chỉ áp dụng khi structured capability của xe là `battery_rental_supported=true`. Mức phí canonical hiện tại là 175.000 VNĐ/tháng cho 1 pin và 300.000 VNĐ/tháng cho 2 pin. Giá mua xe và phí thuê pin hàng tháng là hai khoản khác nhau.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Trước khi báo phí phải kiểm tra đúng mẫu xe, số pin và thời gian hiệu lực của policy. Không áp dụng policy thuê pin cho xe có capability `false` hoặc `unknown`.
