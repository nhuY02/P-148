# Nhật ký 20a — Tách mức liên quan của nguồn

Ngày 2026-10-13. Người dùng yêu cầu tách trường hợp “chưa chắc” và “chắc chắn không liên quan” ra khỏi `related_only`.

Đã thêm hậu kiểm sau `validate_scope` trong đường live: `related_only` giữ cho nguồn khớp trường/cụm tính năng nhưng chưa đủ; `uncertain` cho tài liệu chưa xác nhận thuộc tính hoặc điều kiện nguồn khác yêu cầu; `irrelevant` chỉ khi tất cả nguồn sai xe hoặc structured field khác thuộc tính. `source_relevance.reason` ghi lý do và được trả về trace trang thử. Hai nhãn mới trả thông báo riêng, không gọi Writer và không lưu FAQ. Trang thử hiện nhãn tiếng Việt, trace giữ status gốc. Mở rộng cách nhận ABS bằng “chống bó cứng phanh”. Không sửa Data v4, prompt planner, FAQ hay tool.

Giới hạn: văn bản không nhắc thuộc tính vẫn có thể dùng đồng nghĩa chưa biết nên chỉ gắn `uncertain`. Đây là phân loại nguồn **đã chọn**, không đo coverage hoặc chứng minh toàn bộ dữ liệu không có câu trả lời. Trường hợp không trích được thuộc tính vẫn có thể giữ `related_only`; cần phần 20 shortlist/coverage để cải thiện tiếp.

## Kiểm theo yêu cầu người dùng — 2026-10-13

Ban đầu cổng 8765 do máy chủ cũ (PID 24940) phục vụ, nên lượt “Xe nào có ABS?” đầu tiên còn trả `related_only` và không có `source_relevance`. Không tính lượt đó là kiểm code mới. Đã khởi động lại đúng server bằng Python bundled, PID 27808; health báo `jev_ready=true`, `ai_writer_enabled=true`.

Sau khi nạp code mới, ba câu public chạy qua `/api/full`, mỗi câu bắt đầu bằng `/api/reset` trừ câu ABS ở server mới vốn là phiên mới:

1. “Xe nào có ABS?” → Jev `vehicle_info` 0,98; route/source_status `uncertain`, reason `property_not_confirmed_in_selected_text`; năm tài liệu tính năng được planner chọn không xác nhận ABS; Writer không gọi, FAQ không lưu. Planner 3 lượt, repair 1 lượt. Không kết luận toàn bộ Data v4 không có ABS từ trace này.
2. “Tôi là học sinh, nên mua xe nào?” → Jev `recommend_vehicle` 1,0; route `related_only`, trả ba mẫu Amio, Amio S, Amio S2 từ fact catalog và hỏi thêm tuổi/ngân sách. Planner 1 lượt; Writer có gọi nhưng rewrite bị từ chối (`rewrite unsupported or omitted qualification`), hệ thống dùng fact catalog; FAQ không lưu. Nhánh khuyến nghị chuyên biệt trả trước bộ phân loại hậu kiểm nên `source_relevance=null`.
3. “Xe nào có ABS và giá dưới 15 triệu?” → route `none`, selected_ids rỗng vì `invalid_read_request` ở lượt planner thứ hai; đây là lỗi kế hoạch mở nguồn, không phải kiểm chứng `irrelevant` hay kết luận không có xe phù hợp.

Kiểm cục bộ riêng `classify_related` trên bốn input kiểm soát: sai structured field → `irrelevant`, sai xe → `irrelevant`, tài liệu không xác nhận ABS → `uncertain`, đúng structured field nhưng thiếu kết luận → `related_only`; 4/4 đúng nhãn dự kiến. Các input này không gọi AI, không được tính là ca live.

Kết luận hẹp: hai nhãn `uncertain` và `related_only` đã quan sát live; `irrelevant` mới xác nhận ở mức hàm với dữ liệu kiểm soát, chưa quan sát trong lượt AI live. Chưa có số tiền billed/turn và chưa có đánh giá trên tập câu rộng. `invalid_read_request` và payload planner lớn còn tồn tại, xử lý ở phần retrieval tiếp theo.
