# FAQ xã giao riêng cho CLI

## Mục tiêu

Tạo bộ JSON câu xã giao từ `social_queries (1).json` và đưa vào luồng CLI: câu khớp canonical/alias đã chuẩn hóa được trả ngay; câu có vẻ xã giao nhưng chưa khớp được Jev chọn hoặc bị từ chối tại nhánh xã giao; nhánh này không gọi AI writer. Câu chào kèm yêu cầu về xe tiếp tục luồng thông tin xe.

## Dữ liệu và quyết định

- Nguồn người dùng gửi có 315 câu, 10 nhóm.
- Bộ dùng trong CLI gồm 9 câu chuẩn và 85 alias (94 cách hỏi sau khi tính cả câu chuẩn), gom từ chào hỏi, kiểm tra hiện diện/yêu cầu hỗ trợ cơ bản, cảm ơn, danh tính/trợ lý nói chung và tạm biệt.
- Chỉ giữ câu trả lời xã giao an toàn. Không đưa các nhóm bảo hành/trạm sạc, so sánh, khám phá xe, showroom/lái thử, thắc mắc pháp lý vào đường tắt. Cũng bỏ các câu hỏi về giá/trả góp/khuyến mãi và phản hồi kiểu “đúng rồi/rất hài lòng” để không thay luồng dữ liệu xe hoặc xử lý feedback theo phiên.
- Canonical/alias chuẩn hóa chữ hoa thường, dấu tiếng Việt, dấu câu và khoảng trắng. Bộ xã giao không ghi vào FAQ xe.
- Câu chính xác trả trước Jev. Câu ngắn/có dấu hiệu giao tiếp được đưa qua quyết định xã giao riêng của Jev. Jev chọn mục thì dùng nguyên câu trả lời đã biên soạn; nếu Jev xem đó là xã giao nhưng không chọn mục, hoặc Jev call lỗi, trả thông báo chưa có câu phù hợp và không gọi AI. Câu có tín hiệu nội dung xe/chính sách/giá được giữ ở luồng bình thường.
- Câu hỏi Jev chọn phải là xã giao thuần túy, không có yêu cầu thông tin mới. Với câu kèm giá xe, test xác nhận vẫn vào luồng vehicle source selection.

## Thay đổi

- Tạo `social_faq.json` làm dữ liệu JSON độc lập cho phần xã giao.
- Tạo `social_faq.py` để kiểm schema, phát hiện alias trùng sau chuẩn hóa, tra exact/alias và quyết định khi nào gọi Jev.
- Bổ sung `JevClient.decide_social`, nhánh social hit/refusal trong `logic.py`, và nạp file trong CLI `main.py`.
- Thêm `tests/test_social_faq.py` cho exact, Jev chọn, Jev không chọn, câu hỗn hợp, provider mapping và alias uniqueness.

## Kiểm chứng

- Kiểm riêng sau lần tự rà: `python -m unittest chat_cli_lab.tests.test_social_faq -v` — 8/8 đạt.
- `py_compile` cho các file mới/sửa — đạt.
- Regression cuối `unittest discover -s chat_cli_lab/tests -q` với Temp trong workspace — 532/532 đạt. Trước đó một lần Windows I/O thay `faq_view.md` lỗi; test alias riêng đạt 24/24, regression cuối sạch.
- CLI smoke `main.py --mode offline --db <temporary JSON> --trace "Xin chào"` với `PYTHONUTF8=1` — route `social_faq_hit`, không gọi Jev/writer. Lượt đầu gặp lỗi console `charmap`; chạy lại UTF-8 đạt.
- `git diff --check` đạt; Git báo `main.py` sẽ đổi LF sang CRLF trên Windows.
- Không gọi API live. Provider và Jev được kiểm bằng response giả có schema cụ thể; chất lượng phân loại trên model live chưa được đo.

## Còn mở

- Một số câu xã giao mới không có trong alias và không có dấu hiệu ngắn/giao tiếp có thể đi vào luồng bình thường. Jev live có thể phân loại sai; cần xem trace thật trước khi nới phạm vi.
- Đã kiểm thử Jev live ngày 2026-10-12 với 20 câu tổng hợp mới: 12 câu Jev chọn FAQ, 2 câu Jev nhận là xã giao nhưng không chọn được mục nên sẽ bị từ chối, 6 câu Jev trả `not_social` hoặc `uncertain` để quay về luồng thường. Hai câu xã giao mới bị từ chối là “Chào shop, mình ghé hỏi chút” và “Rất vui được gặp bạn”; đây là lỗi recall cần cân nhắc thêm alias hoặc điều chỉnh danh sách ứng viên.
- Hai câu vừa hỏi hỗ trợ/tra cứu được Jev chọn khác nhau: “Bạn hỗ trợ mình được chứ?” chọn FAQ hỗ trợ; “Bạn có thể giúp mình tra cứu không?” được xếp `not_social`. Điều này tránh trả câu xã giao cho yêu cầu cần tra cứu, nhưng làm câu hỏi hỗ trợ chung đi tiếp luồng thường.
- Cả hai câu chào/cảm ơn kèm câu hỏi xe và hai câu xe thuần túy đều được phân loại `not_social`, không chọn FAQ xã giao. Câu mơ hồ “Ừm, vậy à?” được xếp `uncertain`, không nhận nhầm là social.
- Exact/alias lookup cục bộ: 94/94 cách hỏi trỏ về entry. Usage provider báo tổng 50.382 input tokens, 2.742 output tokens, cost USD 0.002116044; đây là số do provider trả về. 20 ca đều thành công, không gọi Vilao/AI writer; context gửi Jev để trống. Log: `description/live_social_faq_20261012.jsonl` và `description/live_social_faq_20261012.summary.json`.
- Kết quả live chỉ đo schema và mẫu câu tổng hợp nhỏ, không phải đánh giá độ chính xác tổng quát. Lần gọi đầu trong sandbox bị lỗi mạng; lần chạy được cấp quyền mạng hoàn tất đủ 20 ca.

## Bổ sung alias sau live test

- Thêm “Chào shop, mình ghé hỏi chút” vào `greeting_question_preface` và “Rất vui được gặp bạn” vào `greeting_new_customer` theo hai ca Jev nhận là xã giao nhưng không chọn được mục.
- Test exact sẽ xác nhận cả hai đi thẳng vào FAQ xã giao, không cần Jev hoặc AI writer; kiểm tra uniqueness chuẩn hóa vẫn áp dụng trên toàn bộ câu và alias.

## Audit toàn lab 2026-10-12

Scope social chỉ được nhận khi confidence scope và confidence FAQ cùng đạt; uncertain/provider failure trở lại normal route. Test social_faq 9/9 và regression trong audit. Không thêm alias hoặc chỉnh JSON xã giao trong lượt audit.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.
