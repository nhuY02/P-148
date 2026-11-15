# 14 — Lưu FAQ mới an toàn

**Yêu cầu mới đã triển khai 2026-10-11:** lưu rewrite/canonical/proof sau numeric/source guard và semantic verify. Cache check proof/replay/hash không gọi model; alias raw/canonical trỏ cùng key, cap32, dedup/usage/TTL30ngày, orphan cleanup. Reject từ alias cập nhật original FAQ, giữ alias nếu source/scope/meaning vẫn được kiểm, clear khi khác. Bằng chứng và dung lượng DB tạm ở [log](../description/17_natural_writer.md).

**Ưu tiên yêu cầu mới đã duyệt:** production source schema3 lưu ngay đáp án public có nhiều chứng cứ/replay tool và điều kiện, không đợi phản hồi. Silent không là user_confirmed. Có thể cache câu giá/ngân sách chung theo exact scope; không cache PII/thu nhập riêng hay input chỉ lấy từ phiên. FAQ hit trước Vilao, reject dispute rồi chỉ cập nhật sau kiểm chứng. Các mục không lưu mọi kết quả tham số và commit theo sự kiện là yêu cầu lịch sử schema2, còn áp dụng fixtures/providers cũ. Xem description/17_faq_reuse.md.

**Trạng thái:** Hoàn thành phần14 ngày 2026-10-11; test riêng 13/13 OK, mock/offline/SQLite tạm. Giới hạn admission và API chưa kiểm ở log.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 9), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 05_faq_hit_validation, 13_answer_validation.

**Nút flowchart:** L → M → N/R.
**File dự kiến khi triển khai:** storage.py, logic.py, test TTL/privacy và README nếu cần. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Tạo version/schema hoặc key mới từ QueryFrame công khai, điều kiện làm đổi đáp án, answer_parts đã kiểm và fingerprint Data v4.
- Chỉ lưu khi grounded, nguồn hợp lệ và đáp án không phụ thuộc hồ sơ, ngân sách, thu nhập, quãng đường hay điều kiện trả góp cá nhân.
- Không lưu raw câu người dùng có thông tin riêng, câu hỏi đang chờ làm rõ hoặc lời writer không qua kiểm.
- Giữ TTL 30 ngày và cập nhật state/faq_view.md từ SQLite sau thao tác save/touch/prune.

## Luồng của phần này

Đáp án đã qua validator → xét tái sử dụng/riêng tư → đủ điều kiện: lưu FAQ; không đủ: chỉ trả lời.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- Q&A công khai “Evo có cổng USB không?” có thể lưu khi fact và nguồn đã kiểm.
- “Ngân sách 15 triệu, gợi ý xe” và “ngân sách 20 triệu” chỉ dùng cùng phép lọc, không tạo hai hàng FAQ.

## Kiểm chứng khi triển khai

- Test lưu/hit lại một FAQ tĩnh, đổi điều kiện/nguồn thì miss, hết TTL thì không dùng.
- Test nhiều mức ngân sách và câu chứa thu nhập không tạo mục FAQ chung; faq_view.md khớp SQLite.

**Hoàn thành khi:** FAQ mới chỉ chứa đáp án an toàn có thể dùng lại mà không lộ hồ sơ phiên.


## Điều chỉnh theo yêu cầu người dùng 2026-10-11

Thay chính sách tự lưu ngay bằng ứng viên trong phiên. Lưu/cập nhật khi accept tự nhiên được AI xác định, chuyển câu hỏi hoặc thoát phiên; không phản hồi không có nghĩa hài lòng. Kiểm nguồn hiện tại, replay và validator vẫn bắt buộc. FAQ bị chê thành disputed, chạy AI lại với câu gốc/phản hồi; bản thay thế phải được kiểm chứng, transaction thay cả câu hỏi/đáp án. Không có câu hỏi feedback mẫu; other tiếp tục planner. Xem description/16_feedback_faq.md,24test mới và kết quả cuối283/283 +62/62.
