# FAQ không gọi model cho runtime native

Mặc định `NATIVE_FAQ_ENABLED=true`. Khởi động lại backend/CLI để nạp tính năng; đặt `NATIVE_FAQ_ENABLED=false` để quay về vòng model cho mọi câu. Không ảnh hưởng runtime legacy.

## Luồng

`run_turn()` tra FAQ trước khi khởi tạo provider client. Khớp duy nhất một alias active, đủ dữ liệu và qua verifier thì trả `path=faq`, `stop_reason=faq_hit`, `faq_id`, token/model_calls/cost bằng 0. FAQ động vẫn gọi tool đọc local nên tool_steps có thể khác 0. FAQ miss chuyển nguyên yêu cầu và state sang native; không gán intent để bắt LLM chọn tool.

`faq_bank.json` chứa 20 mục ban đầu: 10 nội dung hướng dẫn sử dụng và 10 template dữ liệu. Các mục động lấy giá mua kèm pin, màu, tầm chạy/cấu hình một pin, tốc độ, yêu cầu giấy phép/đăng ký, link, danh sách rẻ nhất và thông tin cơ bản từ catalog hiện tại. Không có đáp án giá được lưu cứng trong bank.

Alias chỉ chuẩn hóa Unicode, hoa/thường, khoảng trắng và dấu câu cuối. Dạng không dấu được tạo từ alias đã khai báo. Không bỏ số, đơn vị, phủ định hoặc điều kiện; không fuzzy/embedding và không gọi model để xác nhận FAQ hit.

## Quy tắc bỏ qua

- Nhiều mục cùng khớp, entry draft/tắt, schema/version bank không hỗ trợ, nguồn/tool lỗi, thiếu facts hoặc verifier không đạt.
- Câu có phần thêm ngoài alias, địa phương, giá chưa gồm pin, cấu hình khác, câu ghép và tham chiếu “xe này/mẫu thứ hai” không được khớp bằng một đoạn câu.
- Có pending clarification hoặc pending action thì bỏ qua FAQ để không nuốt câu trả lời/xác nhận đang chờ.
- FAQ động chỉ trả trong phiên mới hoặc chuỗi toàn FAQ đã đánh dấu context-safe. Sau một lượt LLM hoặc hội thoại nhập từ runtime cũ, FAQ động bỏ qua một cách bảo thủ để tránh mất điều kiện địa phương/cấu hình đang áp dụng. FAQ hướng dẫn rõ nghĩa vẫn có thể trả; không tự đánh dấu lại phiên có ngữ cảnh chưa rõ thành context-safe.

Chưa dùng FAQ cho lời khuyên an toàn, phí thuê pin, chính sách tín dụng hoặc thao tác ghi. Câu hỏi này đi qua native và nguồn hiện có.

## Dữ liệu và bảo trì

Facts được đọc lại qua tool khi hit. Fingerprint catalog và source registry được kiểm trước mỗi lượt FAQ, invalidates cache catalog khi nội dung đổi. Bank được đọc lại mỗi lượt, có version và fingerprint riêng. Không có cache câu trả lời sinh bởi LLM, không tự lưu PII/hồ sơ vào FAQ dùng chung; vì vậy không có mục tự sinh cần TTL trong bản đầu.

Để thêm mục: thêm ID duy nhất, alias đầy đủ, status, kind và template/field đã hỗ trợ. Mục nội dung tĩnh phải được kiểm nội dung; nguồn editorial hiện tại là chính bank được quản lý trong repo. Các thông tin sản phẩm phải có nguồn catalog, không đặt vào answer tĩnh. Dùng draft trong quá trình soạn và chỉ đổi active khi đã kiểm thử. Thêm case chuẩn, cách hỏi tương đương và near-miss có điều kiện làm đổi đáp án. Không mở rộng regex chỉ để tăng hit rate.

History, last_models, sources, cards và ownership/persistence dùng hợp đồng hiện có. FAQ giữ nguyên model_calls_total, chi phí phiên và pending handoff. API thêm faq_id và response_mode=faq; CLI hiện ID FAQ. Log chỉ ghi ID/version/hit, không ghi nội dung cá nhân.

## Kiểm thử và đo

```powershell
.venv/Scripts/python.exe -m pytest tests/test_native_faq.py -q
.venv/Scripts/python.exe -m eval.native_faq_benchmark
```

Runner ghi `reports/native_faq_coverage.json`, gồm 20 seed, 100 câu tư vấn và lượt đầu của 64 ca pipeline. Chỉ đo độ bao phủ exact FAQ, không gọi model cho miss. Coverage không phải độ chính xác ngữ nghĩa và không phải mức tiết kiệm đã đo bằng A/B live; model_calls=0 ở FAQ hit được kiểm trực tiếp bằng test chặn khởi tạo provider.
