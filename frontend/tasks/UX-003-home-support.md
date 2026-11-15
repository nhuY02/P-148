# UX-003 — Khu vực Hỗ trợ trên trang chủ

## Mục tiêu

Giúp khách phân biệt được các kênh hỗ trợ đang có và đi thẳng tới kênh phù hợp.

## Phạm vi

- Trang chủ có khu vực `#ho-tro` với tư vấn AI, yêu cầu nhân viên liên hệ và tổng đài CSKH VinFast.
- Liên kết “Hỗ trợ” ở footer trỏ đến `/#ho-tro`.
- Tư vấn AI dẫn đến `/advisor`; yêu cầu nhân viên dẫn đến `/deposit`; số CSKH dùng liên kết gọi điện.
- Hiển thị rõ mô tả chức năng từng kênh trên desktop và điện thoại.

## Ngoài phạm vi

- Không tạo luồng hỗ trợ kỹ thuật/bảo hành mới hoặc thay đổi backend.
- Không thay đổi nội dung chính sách bảo hành hay số liên hệ hiện có.

## Nghiệm thu

- Từ bất kỳ trang public nào, bấm “Hỗ trợ” ở footer sẽ mở trang chủ tại khu vực hỗ trợ.
- Ba lựa chọn mô tả đúng AI, yêu cầu nhân viên liên hệ và tổng đài CSKH.
- Các liên kết đi đúng route/điện thoại; bố cục đọc được ở màn hình hẹp.
