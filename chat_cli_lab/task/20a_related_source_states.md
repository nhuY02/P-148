# Task 20a — Tách `related_only`

1. `parse.py`: nhận ABS và cách nói “chống bó cứng phanh” thành cùng feature.
2. `source_answers.py`: phân loại hậu kiểm `related_only|uncertain|irrelevant` từ thuộc tính đã trích, nguồn được chọn và lỗi scope. Chỉ gán `irrelevant` khi chứng minh được sai xe hoặc sai trường structured.
3. `logic.py`: cập nhật `source_selection.status`, `source_relevance.reason`, route và thông báo; không cho Writer/FAQ dùng hai nhãn mới.
4. `jev_faq_lab_server.py` và `jev_faq_lab.html`: trả reason trong trace và hiện nhãn tiếng Việt cho ba route này.
5. Ghi giới hạn vào description và trạng thái root. Giữ Data v4 chỉ đọc.

## Kiểm khi người dùng yêu cầu

- ABS chọn tài liệu tính năng chung không nhắc ABS → `uncertain`, không gắn nguồn đó vào đáp án.
- Hỏi tốc độ, chỉ chọn fact giá structured → `irrelevant`.
- Hỏi một xe, chỉ chọn fact xe khác → `irrelevant`.
- Fact đúng trường nhưng chưa đủ để kết luận toàn câu → `related_only`.
- Điều kiện cấu hình sai → `uncertain`; không diễn giải thành thuộc tính không có.
