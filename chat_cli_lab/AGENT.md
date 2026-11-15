# Hướng dẫn Codex triển khai `chat_cli_lab`

**Writer/alias cập nhật 2026-10-11:** source/tool WriterClient được natural_rewrite và verify_rewrite; không còn bắt literal trên đường này. Guard numeric/unit/entity/date/PII/citation và semantic review trước lưu, cache proof replay nguồn không gọi verifier lại. Alias raw/canonical share key; tối đa32/FAQ,30ngày không dùng, cleanup/index usage. Same original/scope/evidence rewrite giữ alias đã kiểm; đổi nguồn thì xóa. Xem description/17_natural_writer.md; luật xóa mọi alias khi update và literal production bên dưới là lịch sử, legacy fixtures vẫn literal. Không suy6ca live controlled-selection thành bảo đảm source AI hoặc mọi câu.

**Trạng thái 2026-10-11:** đã triển khai tool18 và cleanup17 theo yêu cầu riêng của người dùng. Tool18 được kiểm bằng providers controlled, chưa đo API live cho tool plans. Kết quả cleanup hiện hành xem description/17_cleanup_and_docs.md; số kiểm lịch sử18 không thay kết quả17. Không coi sự tồn tại trang/API là tool đã nối vào chat; kiểm injection, schema và nguồn input khi sửa tiếp.

**Cập nhật người dùng đã chốt:** WriterClient live dùng plan_sources, AI chọn catalog/tài liệu/tool trực tiếp; QueryFrame lexical validator không gate đường này. Nguồn/ID/raw amount/phép tính vẫn kiểm. FAQ schema3 nhận nhiều chứng cứ và cảnh báo liên quan, lưu ngay khi kiểm chứng dù chưa phản hồi; FAQ hit trước Vilao, feedback được AI đọc cùng source selection khi miss. Reject → disputed → AI sửa → kiểm chứng → cập nhật. Scope/PII/nguồn/tool replay vẫn kiểm; không tự nâng FAQ legacy. Xem description/17_faq_reuse.md; test controlled không chứng minh model mới đã chạy live.

Tài liệu này áp dụng khi triển khai các phần đã chia trong `spec/`, `task/` và `description/`. Mỗi phần có cùng mã và tên file ở cả ba thư mục. Thực hiện **một phần trong một lần**, theo thứ tự phụ thuộc; sau khi bàn giao một phần thì dừng, chờ người dùng yêu cầu làm phần tiếp theo.

## Trước khi bắt đầu một phần

1. Đọc `../WORK_STATUS.md` trước, sau đó kiểm tra code và test hiện tại. Nếu trạng thái ghi trong tài liệu khác code, lấy code làm chuẩn và sửa lại `WORK_STATUS.md`.
2. Đọc `spec/<mã>.md`, `task/<mã>.md` và `description/<mã>.md`; đối chiếu phần liên quan trong `PLAN_FAQ_GATE_AI.md` và `report_faq.md`. Xác định rõ đầu ra, phạm vi file và điều kiện hoàn thành của phần đó.
3. Nếu yêu cầu của người dùng còn thiếu thông tin quan trọng, hỏi 2–3 câu ngắn trước khi làm phần phụ thuộc vào câu trả lời. Không tự đoán mục tiêu.

## Chu trình bắt buộc cho từng phần

1. **Làm:** chỉ triển khai phạm vi của phần đang chọn. Không làm trước phần kế tiếp. Nếu phát hiện thiết kế trong task không khớp code hoặc dữ liệu thực tế, ghi rõ phát hiện và lý do điều chỉnh vào `description/<mã>.md`.
2. **Test lần đầu:** chạy test liên quan và kiểm tra kết quả thực tế, gồm cả trường hợp lỗi/biên được nêu trong task. Không ghi test là đạt nếu chưa chạy hoặc chỉ dự đoán kết quả.
3. **Đối chiếu:** so từng mục trong spec và task với code, dữ liệu, đầu ra và kết quả test vừa có. Ghi mục nào đạt, chưa đạt, hoặc phải đổi vì bằng chứng thực tế.
4. **Tự phản biện:** tìm lỗi còn sót, giả định thiếu chứng cứ, nhánh chưa xử lý, giá trị hoặc câu trả lời bị fix cứng, sai ranh giới Jev–AI–code, sai đơn vị/số tiền, rò dữ liệu phiên vào FAQ và nguy cơ làm hỏng hành vi cũ. Chỉ kiểm những rủi ro liên quan đến phần đang làm; ghi phát hiện cụ thể, không viết nhận xét chung chung.
5. **Chỉnh sửa:** sửa các thiếu sót đã tìm thấy; nếu không thể sửa trong phạm vi phần này, ghi lý do và vấn đề còn mở. Sau khi sửa, đối chiếu lại các mục bị ảnh hưởng.
6. **Test lần cuối:** chạy lại test cần thiết **sau thay đổi cuối cùng** và ghi lệnh cùng kết quả thật. Nếu còn lỗi hoặc chưa chứng minh được điều kiện hoàn thành, không đánh dấu phần đó là xong.
7. **Bàn giao và dừng:** chỉ kết luận hoàn thành khi spec/task đã được đối chiếu, tự phản biện đã được xử lý hoặc nêu rõ giới hạn, và test cuối đạt. Tóm tắt file đã sửa, kết quả kiểm chứng, vấn đề còn lại; dừng trước phần kế tiếp để người dùng xem và quyết định tiếp tục.

## Ghi log và trạng thái

- Dùng `description/<mã>.md` làm nhật ký **thực tế** của phần tương ứng: thời điểm, từng bước làm, cách làm, file sửa/tạo, quyết định, lệnh test, kết quả, đối chiếu spec/task, phản biện, sửa lại, test cuối, vấn đề còn mở và bước tiếp theo. Giữ nội dung đã ghi; không điền kết quả giả cho phần chưa làm.
- Duy trì `../WORK_STATUS.md` với mục tiêu hiện tại, việc đã hoàn thành, việc đang làm, file sửa/tạo, quyết định quan trọng, lỗi/vấn đề còn tồn tại và bước tiếp theo. Cập nhật ngay sau một mốc quan trọng, khi có nguy cơ gián đoạn, khi chưa hoàn thành hoặc khi context/hạn mức còn khoảng 10%.
- Nếu dừng giữa phần, ghi chính xác điểm dừng và những test chưa chạy; lần sau tiếp tục từ đó, không làm lại việc đã hoàn thành nếu không cần.

## Ranh giới thực hiện

- Giữ `data_v4` ở chế độ chỉ đọc. Không sửa `.env`, bí mật, hoặc FAQ JSON thật để phục vụ test; dùng dữ liệu test tách biệt. `state/faq.json` là dữ liệu FAQ bền vững và có thể chỉnh; SQLite chỉ là bộ nhớ trong tiến trình.
- Không tạo nhánh, stash, bản sao dự phòng, commit hoặc push nếu người dùng không yêu cầu. Giữ nguyên thay đổi có sẵn của người dùng.
- Không gửi dữ liệu cá nhân đến API live nếu chưa có quyền phù hợp; nếu đã được cho phép trong phiên thì dùng đúng phạm vi đã cho phép. Phân biệt rõ test offline/giả lập với kiểm thử API thật.
- Chỉ lưu FAQ công khai, có thể dùng lại và đã được kiểm chứng; thông tin riêng của phiên và câu hỏi chưa rõ ý ở trạng thái phiên, theo kế hoạch đã chốt.

## Runtime và trạng thái hiện hành

Cleanup17 tách offline executor khỏi live; interpret/compose production và dead FAQ bridge đã bỏ. Tool18 tiếp tục dùng injection Data v4. Trace gọi “Kế hoạch dùng”; tài liệu README/LOGIC_AND_JEV/report phản ánh cùng luồng. Kiểm cuối và giới hạn live xem description/17_cleanup_and_docs.md cùng WORK_STATUS, không suy số lịch sử thành kết quả hiện tại.

Một số tests/acceptance dùng tests/compatibility_fixtures.py cho provider labels lịch sử; CLI không import adapter đó. Không xóa rule offline còn dùng để ép tất cả thành live.

Production schema3 lưu ngay sau kiểm chứng; user_confirmed=false đến khi AI xác nhận accept thật. Schema2 candidate/event cũ chỉ còn cho providers/fixtures lịch sử. Reject ngừng dùng bản disputed, bản sửa phải replay nguồn/tool trước cập nhật. JSON phiên chứa thông tin người dùng, không nạp vào FAQ. Không hỏi feedback mẫu. Không ghi im lặng thành hài lòng. Baseline frozenoffline14/15 còn giới hạn FAQhit; không đổi label để ép pass.
# FAQ tương đương — bổ sung 2026-10-11

Schema3 direct source FAQ có alias đã được AI kiểm nghĩa và code kiểm scope/nguồn; exact/alias trả trước model. Jev nhận answer_contract, nhưng Jev riêng chưa đủ để nhận alias mới. Giữ replay/TTL/fingerprint/disputed/payload, xóa alias khi cập nhật đáp án. Tool/related-only chưa alias. Không suy kết quả live bộ development thành bảo đảm mọi câu; xem description/17_faq_equivalence.md. Kế hoạch thu gọn chứng cứ vẫn chưa triển khai.
