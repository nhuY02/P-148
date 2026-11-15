# P-148 chat CLI lab

**Rà logic 2026-10-12:** code kiểm độc lập xe/điều kiện của chứng cứ trước trả direct và trước lưu/hit FAQ; giá nearest/filter giữ đúng tập xe do phép tính chọn. Social chưa chắc/lỗi provider đi tiếp luồng thường; writer không được đổi dấu số; FAQ chặn số điện thoại có dấu cách/gạch/ngoặc. CLI live hiện **tạm tắt thực thi Tool18** tại `main.py`; tool giá trong source selection vẫn hoạt động. Các mô tả Tool18 bên dưới áp dụng khi bật flag. Kết quả từng phần, full/acceptance và API thật: [nhật ký audit](description/audit_logic_20261012.md).

**Lịch sử gate FAQ 2026-10-12 (đã thay bằng flow intent-only):** lần triển khai trước dùng Jev chọn key; quyết định hiện tại bỏ semantic Jev FAQ. Chi tiết hiện hành ở phần Runtime bên dưới.

**Context chứng cứ 2026-10-12:** planner nhận toàn catalog, tài liệu chung và tài liệu của xe trong phạm vi; tài liệu khác có mục lục để AI chọn theo ý nghĩa, không lọc từ khóa. Preview không được dùng làm chứng cứ: mở nguyên văn trước trả lời. Thiếu/uncertain mở full; scope xe chưa xác định mở full ngay. Payload dùng bảng giữ nguyên ID/text/điều kiện/số/nguồn. Trace `source_context` ghi từng lượt, số record/token; lượt mở rộng có thể tốn hơn luồng full. [Log mục 3](description/17_source_context.md).

**Writer mới 2026-10-11:** production source/tool cho AI viết lại câu chuẩn và từng part tự nhiên. Code kiểm số/đơn vị/xe/date/nguồn, AI verify riêng kiểm nghĩa/coverage trước khi áp dụng và lưu. Rewrite mới thêm1verification call; FAQ hit không gọi writer/verifier. Raw question và canonical đã kiểm trỏ cùng FAQ; alias tối đa32/FAQ,30ngày không dùng tự dọn. Same evidence/scope rewrite giữ alias hợp lệ, đổi chứng cứ thì bỏ. [Log/test](description/17_natural_writer.md):94/442/62offline,6/6live writer+verifier với source selection controlled. Các mô tả literal dưới đây là lịch sử/fixtures nếu mâu thuẫn với bổ sung này.

## Runtime hiện hành sau phần17

CLI live theo boundary Jev/FAQ của leader: **câu độc lập không có amount/profile/session parameter → code precheck social exact rồi FAQ grounded exact/alias đã kiểm một lần → hit (trừ complaint) thì trả ngay, không gọi Jev/Writer; cache miss hoặc lượt phụ thuộc context/parameter → Jev intent gate → AI source planner nhận câu gốc/context/intent hint để chọn chứng cứ/tool → code kiểm nguồn/tính số → compose_grounded → kiểm chứng và lưu**. Sau Jev không tra FAQ lần hai. Jev không chọn FAQ; intent chỉ là gợi ý, không phải fact.

Bộ mask/rule của team có thể gọi `ChatLab.answer(message, require_jev=True)` cho lượt bắt buộc qua Jev: code bỏ qua mọi FAQ và hỏi lại an toàn nếu adapter Jev vắng mặt. CLI hiện chưa nối bộ mask/rule, nên đường gọi mặc định giữ hành vi trên.

Tool giá hỗ trợ nearest/minimum/maximum/</<=/>/>= với giá mua gồm pin national có nguồn; nearest xếp tối đa5 mẫu gần mức tiền, không đặt khoảng ± hay trần ngầm. Giá khác điều kiện có trong chứng cứ nhưng tool này chưa tính. Các tool18 giữ kiểm input/phép tính. FAQ schema3 nhận nhiều chứng cứ, tài liệu liên quan có cảnh báo và tool/kịch bản giá công khai có thể replay đúng scope. Lưu ngay sau kiểm chứng dù chưa phản hồi (`user_confirmed=false`); bất mãn → disputed → AI sửa → kiểm chứng → cập nhật. PII, thu nhập/điều kiện phiên riêng, tool chỉ lấy input từ lịch sử và đáp án không có chứng cứ không vào FAQ chung. FAQ cũ chưa kiểm không tự nâng version. JSON lưu lựa chọn/chứng cứ/feedback cùng lượt và answered_question. Planner/QueryFrame cùng admission schema2 cũ còn cho fixtures/kiểm lịch sử; production dùng schema3. [Log sửa FAQ](description/17_faq_reuse.md); chưa đo API live của luồng mới.

`offline` là chế độ riêng để kiểm dữ liệu/quy tắc không API, nằm trong `offline_rules.py` và `offline_runtime.py`; không được mô tả là AI live. `tests/compatibility_fixtures.py` giữ provider fixtures lịch sử cho một số tests/acceptance, CLI không import/chọn adapter này. Test pass của fixtures lịch sử không chứng minh production model hiểu câu.

## Chạy CLI

### Trang kiểm tra Jev/FAQ cục bộ

Từ thư mục `chat_cli_lab`, chạy `python -B jev_faq_lab_server.py`, rồi mở `http://127.0.0.1:8765/`. Trên máy hiện tại nếu `python` không có trong PATH, dùng `& 'C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -B .\jev_faq_lab_server.py` trong PowerShell. Có thể đổi cổng bằng `--port 8766`. Trang có ba cách kiểm: Jev riêng với context rỗng; FAQ exact/verified-alias trước rồi Jev khi miss; hoặc Jev → AI chọn nguồn → viết đáp án, luôn bỏ qua FAQ bằng `require_jev=True`. Ô `Buộc gọi Jev` chỉ áp dụng cho nút FAQ → Jev và mô phỏng tín hiệu ưu tiên từ rule bên ngoài; nó không chạy mask/rule thật. Nút đầy đủ giữ ngữ cảnh giữa các câu; `Đặt lại phiên thử` xóa ngữ cảnh và bản sao FAQ tạm.

Server chỉ nghe `127.0.0.1`, đọc key từ `.env` cạnh `main.py` và dùng bản sao FAQ tạm trong `state`; không ghi `state/faq.json` thật. Nút đầy đủ gửi câu hỏi và catalog/RAG cần thiết tới API AI được cấu hình, đồng thời dùng luồng tool đang tắt như CLI live hiện hành. Khi có chứng cứ trực tiếp, Writer tóm tắt phần liên quan đến câu hỏi; link nguồn từ metadata được liệt kê dưới đáp án. Với câu tư vấn học sinh được chọn `related_only`, code trình bày tối đa ba mẫu đã được AI chọn có tên và thông số catalog, Writer chỉ diễn đạt lại chứng cứ đã chọn, rồi hỏi tuổi/ngân sách trước khi chốt; không khẳng định điều kiện lái xe hay lưu FAQ. Các trường hợp `related_only` khác vẫn báo thiếu chứng cứ ngắn. Nút `Xem nguồn chi tiết` hoặc câu `nguồn chi tiết` trong trang mới mở nguyên văn tài liệu đã dùng. Jev/AI có thể dừng ở bước hỏi lại hoặc thiếu chứng cứ; trace cho biết nhánh thực tế. Chỉ nhập câu hỏi công khai. Đóng server bằng Ctrl+C để dọn bản sao tạm.

Khi nhiều fact dùng cùng một URL, trang hiển thị URL đó một lần ở dòng `Nguồn` dưới đáp án. Nguồn chỉ có metadata nội bộ mà không có URL sẽ hiện tên kèm `(không có link)`; trang không tự gán URL của nguồn khác cho fact đó. Chi tiết từng chứng cứ vẫn xem được qua `Xem nguồn chi tiết`.

Với câu hỏi **định tính, tổng quát** về lợi ích xe điện so với xe xăng mà dữ liệu P-148 không đủ chứng cứ, người dùng đã chọn cho AI dùng kiến thức chung. Đường này ghi rõ `chưa được dữ liệu P-148 kiểm chứng`, không gắn link nguồn giả, không lưu FAQ và không nhận câu hỏi có mẫu xe hoặc số liệu/chi phí cụ thể. Các tài liệu `related_only` không được đưa vào nút nguồn chi tiết nếu không dùng để trả lời.

Trong `C:\Users\DELL\Desktop\VinUni\P-148\chat_cli_lab`:

```powershell
.\run.ps1 -Mode offline --trace
.\run.ps1 -Mode live --trace
.\run.ps1 -Mode live --json "Giá Evo?"
```

Live đọc `.env` cạnh main.py (hoặc `--env-file`). Jev dùng TYPESAFE_API_KEY/TYPESAFE_API_URL/TYPESAFE_MODEL_NAME; planner/review/writer dùng OPENAI_API_KEY/OPENAI_BASE_URL/MODEL_NAME. Không ghi key vào trace/JSON. `run.ps1` dùng Python hiện có, fallback Python bundled khi không tìm thấy; Python3.10+.

Lệnh phiên: `/quit` đóng phiên, `/reset` xóa RAM và ghi sự kiện reset; EOF/Ctrl+C cũng đóng phiên. FAQ schema3 đã kiểm được lưu ngay, không cần đợi thoát. `--db` chọn file JSON FAQ; `--data-root` chọn Data v4; `--stats` xem FAQ, `--prune` dọn FAQ quá hạn. `--json` một câu xuất một object có sự kiện session_close.

## Data và file xuất

- Data v4 là nguồn chỉ đọc: catalog thông số/offer/cấu hình, policies, RAG, source registry/rules và energy_profiles.
- Fingerprint gồm6file runtime, kể cả structured/energy_profiles.json. Giá/range/charging phải có nguồn và điều kiện đúng; null không thành0 hoặc “không hỗ trợ”.
- FAQ bền vững và có thể chỉnh: `state/faq.json` (nguồn dữ liệu chính); `state/faq_view.md` là bản đọc nhanh. CLI nạp JSON khi khởi động và ghi JSON sau mỗi thay đổi; sau khi sửa tay, khởi động lại CLI để nạp nội dung mới. SQLite chỉ là bộ nhớ tạm trong tiến trình.
- Phiên RAM xuất `state/sessions/session_<id>.json`, gồm history/latest_state, query/evidence/feedback, tool_requests/tool_results/input_changes/tool_inputs. CLI in đường dẫn file. JSON chỉ để kiểm tra, sửa JSON không đổi Data/DB/RAM; phiên mới không tự nạp lịch sử.
- File phiên chứa nội dung người dùng nhập. Hồ sơ và mô phỏng theo quãng đường/khoản vay không dùng làm FAQ chung.

## Cách trả lời và FAQ

Câu tổng quan catalog qua QueryFrame list được trình bày xem nhanh tối đa5mẫu có nguồn khi danh sách dài; tên chọn trải qua các prefix khác nhau, không phải xếp hạng/gợi ý phù hợp. “Liệt kê tất cả”, “xem danh sách đầy đủ” trả toàn bộ. List có bộ lọc, câu nhiều ý, danh sách ngắn và thông tin một mẫu không bị cắt. Bundle đầy đủ và presentation.full_answer/full_citations vẫn ở JSON phiên; trace preview chỉ tóm tắt proposal writer để không lặp cả danh sách. Chế độ offline rule cũ không dùng formatter này. [Log sửa catalog](description/17_catalog_presentation.md).

Jev intent chọn trong 14 nhãn và qua cổng xác suất của nhãn được chọn (`INTENT_PROB_MIN`, mặc định 0,6). `api_confidence` nếu có chỉ để chẩn đoán. Code exact/alias cache kiểm status/scope/điều kiện/source/version/TTL/disputed trước khi trả FAQ. Cache miss đi source planner; intent/`intent_probability` được gửi dưới `intent_hint` advisory. Planner không được thêm số/fact/nguồn; số và vai trò phải khớp refs/slot đã xác minh. QueryFrame thực thi qua EvidenceExecutor; frame_labels chỉ là nhãn trace/phân loại session-only.

AI review lựa chọn mức đáp ứng/ID chứng cứ. Phần liên quan phải có nhãn giới hạn và nêu yêu cầu đang thiếu, không thay fact đáp án trực tiếp. Trong nhánh review, units.status giữ trạng thái chứng cứ trực tiếp, units.relevance giữ mức liên quan; route related_only không có nghĩa là câu hỏi đã có đáp án. Prompt ưu tiên đoạn hướng dẫn đúng điều kiện, tránh thông số thuộc điều kiện khác. RAG retrieval vẫn từ khóa với shortlist tối đa12đoạn, không khẳng định đọc toàn corpus. Writer chỉ giữ parts đã kiểm; đổi số, điều kiện, nguồn hoặc bỏ giới hạn bị chặn. Catalog thiếu điều kiện không được thay bằng giá/thông số gần giống.

FAQ đủ nguồn/canonical/writer được giữ làm ứng viên RAM; lưu khi AI hiểu accept rõ, chuyển câu hỏi hoặc đóng phiên, sau source revalidation. Im lặng không được ghi là hài lòng. FAQ bị chê thành disputed, ngừng hit; AI phân tích lại, chỉ thay khi đáp án mới được kiểm chứng. Không hỏi câu mẫu “Bạn muốn hỏi thêm hoặc chỉnh điểm nào trong đáp án vừa rồi?”.

## Gợi ý và trả góp

“Xe nào rẻ nhất/đắt nhất” dùng QueryFrame minimum/maximum với price_vnd; executor chọn cực trị giá có nguồn, giữ đồng giá. Mặc định giá mua gồm pin phạm vi national; vùng/loại giá/cấu hình rõ phải khớp nguồn. Không suy giá thiếu thành0, không so giá khác vùng khi chưa chỉ định, không khẳng định rẻ nhất toàn thị trường. Chỉ hỗ trợ cực trị giá, không tự áp dụng cho thông số khác. [Log sửa cực trị giá](description/17_price_extrema.md).

Gợi ý theo giá mua gồm pin cần ngân sách mua đã xác nhận; thu nhập/trả trước/mức góp tháng không thay ngân sách. Không khẳng định xe phù hợp nghề/quãng đường thực tế chỉ từ giá mua. Ngân sách nối tiếp như “12tr thì sao” chỉ cập nhật đúng ngữ cảnh mua đã xác nhận.

Data v4 chưa có hợp đồng trả góp đầy đủ được xác minh. Khi planner hỏi chính sách trả góp qua QueryFrame, EvidenceExecutor dùng gate installment policy và báo thiếu; không tính bằng ưu đãi tài chính chưa xác minh. Khi AI lập ToolRequest mô phỏng có đủ input, tool niên kim18 tính mô phỏng, giữ lãi suất giả định, không xét duyệt/không hứa ưu đãi; chưa gồm phí/bảo hiểm.

## Ba tool18

AI chọn tool allowlist và tham chiếu input có kiểu, code gọi hàm thật từ src/tools qua injection Data v4. Không tự scrape hay bắt buộc gọi frontend/backend. Callers backend cũ không injection vẫn cần src.services hiện còn thiếu, ngoài phạm vi lab17.

- So sánh: `So sánh Evo và Honda` giữ Evo có nguồn và báo Honda chưa có dữ liệu; không thay Honda bằng xe phiên trước. So sánh đủ xe giữ cấu hình/pin và chiều chênh lệch.
- Chi phí: `Chi phí Evo 1 pin 20km/ngày 30ngày/tháng sạc tại nhà 3000đ/kWh 23000đ/lít 2l/100km`.
- Trả góp mô phỏng: `Evo trả góp trả trước 5 triệu 12 tháng 0%/năm`.
- Nối tiếp: `30km/ngày thì sao?`, `đổi sang sạc công cộng 4000đ/kWh` tính lại input thay đổi.

Giá/lãi ví dụ là input mô phỏng, không phải giá/lãi hiện hành. Adapter chưa có bộ giá điện/xăng mặc định xác minh; cần input rõ. Xe xăng chỉ là kịch bản tham chiếu, không phải Honda. Kết quả chỉ năng lượng mỗi tháng, không phải TCO; tiết kiệm có thể âm. Grammar input còn hữu hạn; số có phân cách hàng nghìn/lãi theo tháng trong tool refs chưa được chứng minh. Tool scenario không vào FAQ.

## Đọc trace và tài liệu

`Jev intent` là nhãn/`intent_probability`/`api_confidence`/threshold hoặc mã lỗi; `FAQ gate` ghi exact checks và lý do cache miss/hit; `Định tuyến` ghi branch/reason; `Kế hoạch dùng` chứa source/query_frame/tool plan. `intent_hint` là advisory và theo cùng câu gốc/context. `AI đọc phản hồi (cùng lượt chọn chứng cứ)` có shared_call, không phải một request Vilao thêm. `Tool` có inputs/provenance/output/warnings; `Model viết` tách called/applied. FAQ cache hit không gọi writer; cache miss dùng planner. Offline không gọi model.

- [Chi tiết logic và trace](LOGIC_AND_JEV.md)
- [Contract](DATA_CONTRACT.md)
- [Flow hiện hành](report_faq.md)
- [Kế hoạch triển khai và lịch sử](PLAN_FAQ_GATE_AI.md)
- [Log17](description/17_cleanup_and_docs.md), [log18](description/18_data_and_tool_answers.md), [lượt kiểm trước17](description/recheck_all_2026_10_11/README.md)

## Test

Tại root P-148:

```powershell
$env:PYTHONUTF8='1'
python -B -m unittest discover -s chat_cli_lab/tests -p 'test_*.py' -v
python -B -m unittest discover -s chat_cli_lab/acceptance -p 'test_*.py' -v
```

Trong sandbox Windows, TEMP/TMP đặt ở chat_cli_lab/tests để tạo fixtures tạm. Tests dùng FAQ bộ nhớ/DB tạm. Fixtures lịch sử và providers controlled được ghi riêng với live. Kết quả hiện hành và lỗi/giới hạn xem log17; không dùng số live lịch sử để xác nhận API của phiên bản mới. Baseline offline cũ14/15: kỳ vọng FAQhit không đạt trên đường offline không có AI verification để lưu FAQ; cache pipeline hiện hành được kiểm riêng. Không sửa nhãn baseline để ép pass.
# FAQ tương đương (cập nhật 2026-10-11)

Jev không nhận FAQ candidates. FAQ chỉ trả bằng code khi exact/alias đã lưu được kiểm scope, điều kiện, nguồn, trạng thái và freshness. Câu paraphrase chưa có alias đi source planner để tìm chứng cứ; task runtime Jev/FAQ hiện không tự tạo alias semantic mới. Câu khác pin, vùng, loại chi phí hoặc thêm ý không dùng nguyên FAQ giá. FAQ được lưu trực tiếp trong `state/faq.json`; đây là nguồn dữ liệu chính và có thể chỉnh bằng trình soạn văn bản. SQLite chỉ còn bộ nhớ tạm trong tiến trình. `faq_view.md` là bản đọc nhanh. [Luồng Jev/FAQ](spec/04_jev_decision.md). Context nguồn đã thu gọn có đường mở rộng theo [log mục 3](description/17_source_context.md).
