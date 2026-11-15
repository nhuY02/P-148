# 22 — Nhật ký triển khai

Ngày 2026-10-14. Đã triển khai phần 22.

- Trước sửa: `/api/full` luôn gọi `answer(require_jev=True)` nên bỏ FAQ; `save_answer` nhận cả `related_only` nếu qua các kiểm tra khác.
- Quyết định: dùng lại bộ `faq_exact.lookup` và replay nguồn của schema 3; thêm đường thử riêng, giữ phiên và FAQ bản sao.
- File sửa/tạo: `logic.py`, `verified_cache.py`, `jev_faq_lab_server.py`, `jev_faq_lab.html`, `spec/22_jev_first_verified_faq.md`, `task/22_jev_first_verified_faq.md`, file này và `WORK_STATUS.md`.
- Thêm `/api/full-with-faq` và nút “Jev → FAQ → đáp án”; `/api/full` vẫn bỏ FAQ. Một phiên thử dùng chung FAQ bản sao trong thư mục tạm.
- `ChatLab` chỉ tra exact/alias sau Jev khi intent được nhận, đủ ngưỡng, không phải khiếu nại/ngoài phạm vi và không có ngữ cảnh cá nhân/chờ. FAQ trúng đi thẳng ra đáp án có nguồn; trượt đi tiếp lấy dữ liệu. Bản cache schema 3 `related_only` cũ bị từ chối khi replay; bản mới không được lưu.

## Kiểm chứng và đối chiếu

- Lệnh `python -m py_compile ...` lần đầu thất bại vì `python` không có trên PATH. Dùng Python runtime theo đường dẫn tuyệt đối: biên dịch ba file Python thành công.
- Kiểm cục bộ trên bản sao FAQ thật: “Xe nào rẻ nhất?” và “Evo giá mua gồm pin bao nhiêu?” trúng `verified_exact_cache_after_jev`; bản FAQ `related_only` cũ “Dùng xe điện có rủi ro cháy pin không?” bị bác với `cached answer was not direct`; thử lưu lại trả `saved=false, reason=not_verified_answer`.
- Kiểm live `/api/full-with-faq` từ phiên mới: “Evo giá mua gồm pin bao nhiêu?” → `faq_hit`, Jev `vehicle_info`/accepted, Writer không gọi. “Dùng xe điện có rủi ro cháy pin không?” → `source_lookup`, `verified_exact_cache_miss_after_jev`, Writer gọi, câu mới được kiểm trực tiếp rồi chỉ lưu trong FAQ bản sao. Kết quả này không chứng minh mọi câu hỏi sẽ được Jev nhận ổn định.
- Kiểm cục bộ cuối sau sửa: trúng FAQ, đường cũ bỏ FAQ, complaint, câu đang chờ và Jev dưới ngưỡng đều đi đúng ranh giới; biên dịch thành công.
- Spec/task đạt: trật tự Jev → FAQ → nguồn, kiểm cache và nguồn, không cố định đáp án mẫu, giữ hai đường so sánh. `state/faq.json` và Data v4 không được sửa.

## Phản biện và giới hạn

- Lượt live đầu “Xe nào rẻ nhất?” bị Jev đánh `accepted=false` (0,4 < 0,6), nên không tra FAQ và tiếp tục đường dữ liệu. Lượt sau cùng câu được Jev nhận (0,69) và trúng FAQ. Đây là biến động Jev; gate không được bỏ ngưỡng chỉ để ép cache hit. Trace khi chưa tới FAQ đã được sửa từ nhãn “bỏ FAQ” sang `not_reached_after_jev`.
- 30 mục `grounded`/schema 3 trong bản FAQ thật có selection `related_only` (đếm lúc kiểm). Chúng được chặn dùng lại, không xóa dữ liệu thật trong phần này.
- Chưa đo tỉ lệ trúng FAQ hoặc tiết kiệm chi phí trên tập câu rộng. API live phát sinh chi phí theo cấu hình Vilao; chỉ dùng các câu hỏi công khai nêu trên.
