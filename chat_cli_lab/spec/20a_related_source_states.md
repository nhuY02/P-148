# 20a — Tách mức liên quan của nguồn đã chọn

## Mục tiêu

Khi planner trả `related_only`, luồng live không gộp nguồn thiếu xác nhận và nguồn chứng minh được là sai phạm vi vào cùng một nhãn.

## Hợp đồng

- `related_only`: nguồn đúng thuộc tính hoặc tính năng đang hỏi, nhưng chưa đủ để kết luận toàn bộ câu hỏi; trường hợp chưa có thuộc tính trích được giữ nguyên nhãn planner.
- `uncertain`: nguồn đã chọn chưa xác nhận được thuộc tính, hoặc điều kiện nguồn khác điều kiện người dùng yêu cầu. Không khẳng định thuộc tính không tồn tại.
- `irrelevant`: tất cả nguồn đã chọn sai xe được nêu rõ, hoặc tất cả đều là trường structured khác hẳn thuộc tính người dùng hỏi. Chỉ nói nguồn **đã chọn** không khớp, không nói toàn bộ Data v4 không có đáp án.
- Tài liệu văn bản không nhắc cụm thuộc tính đã biết vẫn là `uncertain`, vì có thể dùng cách diễn đạt khác. Trích ABS bao gồm “chống bó cứng phanh”.
- Hai nhãn mới không gọi Writer, không đưa nguồn sai/chưa chắc vào đáp án và không lưu FAQ. Trace giữ lý do phân loại.

## Giới hạn

Đây là phân loại hậu kiểm sau AI chọn nguồn, chưa phải retrieval/coverage toàn catalog. Không dùng nhãn này để suy ra xe có hoặc không có một tính năng. Không thay hợp đồng status mà AI planner gửi.
