# US-007 — ước tính trả góp

- **Một việc:** cho chọn xe, tiền trả trước, kỳ hạn và lãi suất giả định; tính tiền góp/tháng bằng code và hiện tổng chi phí.
- **Nghiệm thu demo:** chặn giá trị sai, hiện công thức/giả định và ghi rõ không phải báo giá tín dụng.
- **Nghiệm thu API:** dùng kết quả tool xác định từ backend khi schema được chốt; không lấy số do LLM tự tính.

## Bổ sung 2026-10-16 — lựa chọn từ chat

- Hai lựa chọn: tự mở `/installment` với thông tin tài chính đã biết, hoặc nhờ AI hỗ trợ điền tiếp.
- Prefill mẫu xe, giá catalog, tiền trả trước, kỳ hạn, lãi suất giả định nếu khách đã cung cấp; không đưa thông tin liên hệ lên URL.
- Thiếu chính sách không chặn mô phỏng; lãi suất giả định phải được khách chọn, không mặc định 0%.
- Giữ cùng mã bản nháp khi chuyển giữa form và chat; kiểm tra tham số và không ghi đè khoản trả trước/kỳ hạn khách đã nêu bằng mặc định.

- **Sửa theo video 2026-10-16:** giới hạn kỳ hạn/lãi suất mô phỏng phải lấy từ schema và được kiểm chứng như giới hạn nhập liệu, không phải điều kiện tín dụng. Mở form trong cùng tab, giữ hội thoại khi quay lại.
