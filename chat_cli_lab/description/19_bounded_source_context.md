# Nhật ký phần 19 — Giới hạn mở nguồn

Ngày 2026-10-13. Bắt đầu từ bảng billing ViLao người dùng cung cấp và kiểm `source_context.py`: `related_only|none|out_of_scope`, read ID sai, tool sai hoặc coverage fallback có thể chuyển sang toàn corpus. Lượt sửa kế hoạch còn nhận `source_request.evidence` full từ `logic.py`.

Đã sửa `source_context.py`: luôn gửi evidence đã mở + index chưa mở; tối đa ba lượt planner, chỉ mở ID được yêu cầu; `related_only|none` dừng, không mở full; lượt cuối còn yêu cầu ID mới thì trả none với `expansion_budget_exhausted`; read ID sai trả none; tool sai để validator phía sau xử lý. Trace thêm `opened_ids`, `stop_reason`; prompt `providers.py` nhận `can_expand=false`. `logic.py` lọc evidence xuống opened IDs trước khi gọi `source_recovery.recover`, tránh sửa ID sai bằng full corpus.

Tự rà: source pool cục bộ vẫn giữ full để kiểm ID; preview chưa thành fact vì ID chưa mở ở lượt cuối chuyển none. `source_context` vẫn có thể gửi nhiều catalog fact và toàn index ngay lượt đầu, nên giới hạn 40K input chưa được giải quyết trong phần này; shortlist thuộc phần 20. Khi planner chọn `related_only` sớm, hệ thống có thể dừng trước khi thấy nguồn tốt hơn; cần đo tỷ lệ trả thiếu chứng cứ và sửa truy xuất shortlist ở phần 20, không suy chi phí giảm đồng nghĩa chất lượng giữ nguyên. Lượt repair có thể thêm một API call nhưng chỉ với nội dung đã mở.

Chưa chạy test, compile, HTTP hoặc API live trong lượt này theo chỉ dẫn cấp trên chỉ chạy khi người dùng yêu cầu kiểm thử. Vì vậy phần 19 **đã sửa code nhưng chưa nghiệm thu**; không có số token, tiền, latency hay độ đúng sau sửa để báo.

Người dùng gửi kết quả live câu “Xe nào có ABS?” từ trang thử: Jev chọn `vehicle_info` 0,98; planner trả `related_only` với 5 tài liệu tính năng; Writer không gọi; đáp án báo thiếu dữ liệu, không lưu FAQ. Kết quả này cho thấy câu không bị gán mẫu có ABS, nhưng trace cũ không có số lượt planner/độ lớn payload nên chưa chứng minh phần 19 tiết kiệm bao nhiêu. Bổ sung `jev_faq_lab_server.py` để hiện số planner/repair call, số record/index, ký tự payload, usage và lý do dừng từ trace đã có. Chưa gọi lại API sau bổ sung này.
