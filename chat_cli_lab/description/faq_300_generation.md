# Thay FAQ theo 300 câu hỏi — 2026-10-11

## Phạm vi và nguồn

- Đầu vào: `faq_question_bank_preview.json` có 300 câu duy nhất; Data v4 (19 mẫu), fingerprint `1d0c4a1b7f220d94085ce689654858aae48a24da614c42f9daa61e6c88ca75f2`.
- Đáp án dùng lại tự động chỉ được tạo từ fact/chunk có `source_id` và qua `save_answer` cùng `check_answer` (replay Data v4). Không dùng writer AI, không gọi Jev/Vilao, không gửi dữ liệu phiên.
- Nguồn bổ sung được kiểm tra trên trang chính thức VinFast cho đặt xe, chính sách, bảo hành, thuê pin, showroom và lưu ý sạc qua đêm; các mục dùng nguồn web ngoài Data v4 giữ `review_only`, không tự trả bằng FAQ. Danh sách URL trong `faq_300_source_review.json`.
- Câu thiếu giá/cấu hình, tồn kho, địa phương, chính sách hiện hành, thông số xe xăng, lãi suất hoặc ngữ cảnh phiên chỉ nêu dữ liệu còn thiếu. Mục `review_only` có `validation_version=0`, không được chọn làm FAQ hit.

## Tự rà soát và sửa

- Rà dữ liệu phạm vi toàn catalog: tầm hoạt động cao nhất phải tính cả cấu hình hai pin (262 km), không dùng duy nhất cấu hình mặc định. Giữ kết quả tổng hợp này ở `review_only`.
- Sửa phép xếp tốc độ/dung tích cốp theo giá trị số thực tế trong Data v4; các kết quả tổng hợp nhiều mẫu vẫn ở `review_only`.
- Câu Q196 có chứng cứ lọc giá nhưng không qua điều kiện cache vì `session_specific`: giữ kết quả lọc có nguồn trong `review_only`, không thay bằng câu từ chối chung.
- Câu trả góp nêu đúng đầu vào còn thiếu; câu hỏi về lịch sử phiên có tham chiếu mã CLI. Các câu trả lời xã giao và phụ thuộc phiên không được phát tự động từ FAQ.

## Kiểm thử thực tế

1. `python build_faq_300.py` (dry-run): 182 `grounded`, 118 `review_only`; không ghi FAQ.
2. `python -m unittest discover -s tests`: 442 test, OK (lượt đầu trước sửa cuối; lượt cuối sau thay FAQ: 442 test, OK).
3. Kiểm tích hợp trên JSON tạm: nạp 300 dòng; 10 câu grounded đi `faq_hit` trong live path không cần provider; Q191 là `review_only`; sửa trái phép một đáp án khiến `check_answer` ném `ValueError('cache payload changed')`. PASS. Hai lần thử script tích hợp đầu thất bại do đường dẫn temp và tên method `ask`; lần kế tiếp bắt đúng exception của tamper; các lỗi này chỉ ở lệnh kiểm thủ công, không phải runtime.
4. `python build_faq_300.py --apply`: ghi `description/faq_300_source_review.json`, thay nguyên tử `state/faq.json`.
5. Đọc lại FAQ thực tế: 300 dòng, 300 ID câu trong report, 182 `grounded`, 118 `review_only`, mọi dòng có đáp án; Q001 đi `faq_hit`. File FAQ khoảng 1,172,608 byte. PASS.
6. Đối chiếu nguyên bộ câu hỏi với `state/faq.json`: 300/300 câu trùng, không còn dòng FAQ JSON cũ. Thử xóa `state/faq.sqlite3` cũ nhưng Windows báo file đang được tiến trình khác sử dụng; không xóa được và không đóng tiến trình của người dùng.

## Giới hạn

- Giá/thông số active phản ánh bản Data v4 và nguồn đã đăng ký trong đó, không phải lời hứa giá hiện hành tại mọi showroom. Không duyệt trực tiếp từng trang sản phẩm cho từng giá trong lượt này.
- 118 mục `review_only` có câu trả lời minh bạch nhưng không được tái sử dụng tự động. Nhiều mục là yêu cầu bổ sung thông tin; một số có nguồn web chính thức nhưng chưa được đưa vào replay runtime.
- Không chạy 300 câu qua API live; phép kiểm là dựng dữ liệu, replay và smoke test nội bộ.
- `state/faq.sqlite3` cũ vẫn còn vì đang bị khóa. CLI mặc định đọc `state/faq.json`; khi tiến trình giữ file SQLite đóng, có thể xóa file legacy nếu muốn dọn hẳn.
