# FAQ trùng câu chuẩn trước Jev — 2026-10-11

## Yêu cầu và hiện trạng

- Người dùng chọn: so khớp câu sau chuẩn hóa chữ; khi câu trùng mục `review_only` cũng trả ngay, nhưng không được gọi là đã xác minh.
- Baseline trên JSON 300 câu: 182/182 mục `grounded` đã `faq_hit` mà không cần provider. Code cũ vẫn phụ thuộc shortlist 4 ứng viên và cho alias đi đường tắt; 118 mục `review_only` không thể hit.
- Spec/task 04–05 vốn yêu cầu Jev kiểm ứng viên; chỉ nhánh câu trùng chuẩn được thay đổi theo yêu cầu mới. Câu khác tiếp tục Jev, rồi AI khi Jev không chọn được FAQ.

## Thay đổi

- `storage.py`: tìm một câu chuẩn còn hạn theo chuẩn hóa của `request_text`, độc lập shortlist, không xem alias là câu chuẩn.
- `logic.py`: kiểm mục trùng trước Jev. Mục `grounded` vẫn qua validator và replay nguồn; mục `review_only` đi route `faq_review_hit`, in cảnh báo và trạng thái chưa kiểm chứng. Câu khác gọi Jev; alias không còn tắt qua Jev.
- `faq_hit.py`: kiểm hình dạng đáp án/nguồn của mục review trước khi trả. URL của nguồn có thể null trong registry Data v4; nguồn thiếu ID/tiêu đề/cấp chứng cứ hoặc nội dung chứa dữ liệu riêng bị chặn.
- Không sửa Data v4 hoặc FAQ JSON thật để test; không gọi API live.

## Tự rà soát và test

- Lượt kiểm 300 câu qua toàn bộ `answer()` trên JSON tạm ban đầu có 5 mục review không qua vì validator buộc URL, trong khi 5 mục có `source_id` Data v4 nhưng URL null. Sửa validator chỉ yêu cầu metadata nguồn có thật; URL có thể null. Hai lần ghi Markdown view liên tiếp trên Windows bị `PermissionError` khi chạy 300 lượt dồn dập; chưa xác định là lỗi runtime thường ngày, vì kiểm định tuyến sau đó không ghi file và test CLI bình thường đạt.
- Sau sửa, kiểm `_classify_turn` trên 300/300 câu trong JSON tạm bằng provider ném lỗi nếu bị gọi: 182 `faq_hit`, 118 `faq_review_hit`, 0 provider call.
- `python -m unittest discover -s tests -p test_exact_faq_routing.py -v`: 5/5 OK. Bao gồm trùng sau chuẩn hóa, review có cảnh báo, câu khác gọi Jev rồi AI, alias phải qua Jev, đáp án sửa sai/hết hạn không đi đường tắt.
- `python -m unittest discover -s tests`: 447/447 OK sau thay đổi cuối.
- `git diff --check` trên file liên quan: không có lỗi whitespace; Git chỉ cảnh báo chuyển LF sang CRLF cho `faq_hit.py` ở lần Git chạm tiếp theo.

## Giới hạn

- `review_only` được trả ngay theo lựa chọn người dùng dù chưa replay nguồn; câu trả lời luôn mở đầu bằng cảnh báo. Câu phụ thuộc phiên trong nhóm này là đáp án chung có giới hạn, không phải phân tích ngữ cảnh mới.
- Không đo Jev/Vilao live trong lượt này. Test provider có kiểm soát chứng minh thứ tự gọi, không chứng minh chất lượng phân loại Jev.
