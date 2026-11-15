# Các nhầm lẫn thường gặp

## THÔNG TIN NGUỒN

- `main_battery_removable=true` không đồng nghĩa `battery_swap_supported=true`.
- `unknown` không phải `false` và không phải `0`.
- IP rating của động cơ/linh kiện không chứng minh toàn xe đi ngập an toàn.
- BMS hoặc chemistry LFP không chứng minh “chống cháy 100%”.
- Giá mua xe, giá pin rời, phí thuê pin và phí đổi pin là các khái niệm khác nhau.
- Cấu hình thương mại mặc định 2 pin không đồng nghĩa xe kỹ thuật bắt buộc đủ 2 pin mới vận hành.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Luôn kiểm tra structured capability, configuration_id và policy_id trước khi trả lời. Không chuyển fact của sibling/platform sang mẫu đang hỏi và không trộn số giữa cấu hình 1 pin với 2 pin.
