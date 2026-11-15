# Kế hoạch `chat_cli_lab`: Jev xét FAQ và liên quan, AI xử lý câu mới

**Trạng thái:** kế hoạch, chưa triển khai runtime. Thực hiện tuần tự từng task; sau mỗi task cập nhật `WORK_STATUS.md`, ghi kết quả kiểm thử thực tế rồi dừng để người dùng xem trước khi sang task kế tiếp.

## 1. Mục tiêu và ranh giới

Luồng đích cho một lượt chat:

```mermaid
flowchart TD
    A[Người dùng] --> B[Code giữ dữ kiện gốc và tìm FAQ ứng viên]
    B --> C[Jev xét FAQ tương đương và mức liên quan]
    C --> D{FAQ hit được code kiểm hợp lệ?}
    D -- Có --> H[Trả FAQ đã kiểm]
    D -- Không --> E{Mức liên quan}
    E -- Rõ ràng ngoài chủ đề --> O[Trả lời ngắn về phạm vi hỗ trợ]
    E -- Liên quan hoặc chưa chắc --> F[AI hiểu câu thành QueryFrame]
    F --> Q{AI xác định được ý?}
    Q -- Ngoài chủ đề --> O
    Q -- Chưa --> P[Hỏi làm rõ và giữ câu đang chờ trong phiên]
    Q -- Rồi --> G[Code kiểm và tra Data v4]
    G --> I{Có chứng cứ đúng điều kiện?}
    I -- Không --> J[Nói rõ thiếu dữ liệu hoặc hỏi thêm]
    I -- Có --> K[AI viết đáp án từ chứng cứ]
    K --> L[Code kiểm đáp án và gắn nguồn]
    L --> M{Đáp án FAQ dùng chung được?}
    M -- Có --> N[Lưu FAQ an toàn rồi trả lời]
    M -- Không --> R[Chỉ trả lời; không lưu FAQ]
```

- Jev có **hai việc**: so với FAQ ứng viên và đánh giá `liên quan / ngoài chủ đề / chưa chắc`. Kể cả khi không có ứng viên, Jev vẫn đánh giá mức liên quan. Jev không chọn fact, không viết đáp án và không quyết định Data v4 đủ chứng cứ hay chưa.
- Chỉ từ chối câu **rõ ràng** ngoài phạm vi. Khi Jev chưa chắc, cho AI diễn giải tiếp để tránh loại nhầm câu có ngữ cảnh mua xe như “lương tôi 8 triệu/tháng”. Không có FAQ không đồng nghĩa với ngoài chủ đề.
- AI ở FAQ miss hiểu câu thành `QueryFrame` có kiểu. Prompt giúp phân biệt thu nhập, ngân sách mua xe, tiền trả trước và mức góp mỗi tháng; code kiểm số, dấu, đơn vị, vai trò của số tiền, phủ định và xe trước khi tra Data v4. AI chỉ viết đáp án **sau khi có chứng cứ**, không tự đặt giá, thông số, mẫu xe hoặc nguồn.
- FAQ hit chỉ trả đáp án đã lưu khi Jev chọn đúng ứng viên **và** code kiểm lại các điều kiện, hạn 30 ngày, fingerprint Data v4, nguồn và trạng thái. FAQ miss không đồng nghĩa với việc Data v4 có đáp án.
- Câu chưa rõ ý được giữ ở trạng thái **chờ làm rõ trong phiên** cùng câu hỏi làm rõ; chưa phải FAQ có đáp án. Sau khi người dùng bổ sung, hệ thống ghép ngữ cảnh rồi mới tra Data v4.
- Câu trả lời thay đổi theo ngân sách, thu nhập, quãng đường hoặc điều kiện trả góp phải **tính lại theo từng lượt**. Không tạo FAQ cho từng giá trị từ 1 đến 100.000.000. Chỉ lưu Q&A công khai, có đáp án dùng lại được và đã kiểm chứng.
- Một chuỗi như `-20km/h` **không tự đồng nghĩa** với `20 km/h` hay “dưới 20 km/h”. Dấu `-` có thể là dấu đầu dòng, dấu âm hoặc cách viết tắt không chuẩn của một ngưỡng. Nếu không có ngữ cảnh xác định toán tử và đại lượng đang hỏi, phải hỏi lại trước cả FAQ hit lẫn tra Data v4.
- Phạm vi chỉ là `chat_cli_lab`. Giữ Data v4 chỉ đọc, CLI offline/live, file xem FAQ tự cập nhật và kho FAQ hiện có trên đĩa. Không tự xóa hay sửa dữ liệu FAQ cũ trong kế hoạch này.

### Lưu gì ở đâu

| Nơi | Lưu | Quy tắc |
| --- | --- | --- |
| FAQ SQLite và `state/faq_view.md` | Câu chuẩn công khai, đáp án đã kiểm, điều kiện, nguồn, fingerprint, hạn dùng. | Chỉ cho đáp án tái sử dụng được; không lưu câu gốc có hồ sơ cá nhân. |
| Phiên chat | Hồ sơ đã xác nhận, số tiền có vai trò rõ, câu đang chờ làm rõ. | Thu nhập không tự biến thành ngân sách; không đưa nội dung phiên vào FAQ chung. Runtime hiện giữ hồ sơ trong bộ nhớ. |
| Data v4 | Fact, catalog và chính sách có nguồn. | Đọc và lọc/tính lại theo tham số mỗi lượt. |

Ví dụ “ngân sách 15 triệu” tạo `recommend(budget_vnd=15000000)`; “ngân sách 20 triệu” chạy lại cùng phép lọc với tham số mới. Không lưu hai đáp án vào FAQ. “Lương 8 triệu/tháng” là `monthly_income_vnd=8000000`, chưa phải ngân sách mua xe; nếu chưa rõ cách mua thì hỏi trả thẳng hay trả góp.

## 2. Hiện trạng cần thay

| Thành phần | Hiện tại | Đích |
| --- | --- | --- |
| Tìm FAQ | `FAQStore.candidates()` lọc theo danh sách intent, rồi xếp theo chồng lấp từ. | Tìm ứng viên không cần biết intent; đo tỷ lệ bỏ sót và kiểm chặt điều kiện sau khi Jev chọn. |
| Jev | `JevClient.decide()` chọn message type, nhiều intent, cờ làm rõ và FAQ. | Chọn key FAQ hoặc `none`, đồng thời đánh giá `related / unrelated / uncertain`; không chọn fact hay intent nghiệp vụ. |
| FAQ miss | Jev intent hoặc AI dự phòng chọn một nhãn hữu hạn; `logic.py` chạy nhánh riêng cho nhãn. | AI hiểu câu thành một hay nhiều yêu cầu có cấu trúc; code kiểm và thực hiện thao tác dữ liệu chung. |
| Gợi ý | `_recommend()` hiện có thể liệt kê xe khi chưa có ngân sách. | Mua trả thẳng cần ngân sách mua xe tối đa; thu nhập không thay thế ngân sách. |
| Câu hỏi chuẩn | Chủ yếu từ `logic.py::canonical()`. | AI đề xuất câu chuẩn; code loại hồ sơ cá nhân và tạo key từ điều kiện có kiểu. |
| Câu trả lời mới | Code tạo `items`, model thường chỉ diễn đạt lại bằng `compose()`. | Model viết từ EvidenceBundle đã chọn; bộ kiểm vẫn có quyền bác bỏ và dùng câu an toàn. |
| FAQ lưu | SQLite có `intent`, answer, sources, TTL; file `faq_view.md` hiển thị tự động. | Chỉ lưu Q&A tĩnh dùng chung, có version/điều kiện/nguồn; không lưu hồ sơ hoặc kết quả gợi ý/tính theo tiền. |

Không kết luận cách mới tốt hơn từ vài trace. Trước khi đổi runtime, cần đo cùng một tập câu hỏi về chất lượng, độ trễ, số lượt API và chi phí. Kết quả live 37/37 ghi trong tài liệu cũ là lịch sử, chưa phải baseline của code hiện tại.

## 3. Mười task nhỏ, làm đúng thứ tự

### Task 1 — Chốt hợp đồng và baseline (chưa đổi runtime)

**Làm:** định nghĩa `FAQDecision` (`selected_key | none`, `related | unrelated | uncertain`, confidence, lý do) và `QueryFrame` cho AI ở FAQ miss. QueryFrame gồm thao tác rộng (`lookup`, `list`, `compare`, `recommend`, `explain`, `clarify`, `out_of_scope`), một hay nhiều `question_units`, entity ID từ catalog, trường cần tra, bộ lọc/điều kiện, phủ định và câu hỏi chuẩn đề xuất. Điều kiện số có kiểu `{field, operator, value, unit}`; tiền phân biệt `purchase_budget`, `monthly_income`, `down_payment`, `monthly_payment_limit`. Dấu âm/dấu gạch đầu câu phải được giữ như tín hiệu mơ hồ, không bị `abs()` hoặc biến thành số dương. Chốt ranh giới FAQ tĩnh/đáp án tính theo tham số và trạng thái phiên chờ làm rõ. Kiểm kê read-only FAQ cũ. Tạo bộ ca độc lập gồm FAQ trùng/khác điều kiện, ngoài chủ đề, thiếu Data v4, phủ định “muốn/không muốn”, giá âm, `-20km/h`, ngân sách khác nhau, lương 8 triệu/tháng, trả góp, nhiều ý và câu nối tiếp.

**File dự kiến:** tài liệu hợp đồng mới trong `chat_cli_lab/`, test/fixture đánh giá mới; chỉ đọc `state/faq.sqlite3` nếu cần kiểm kê, không sửa DB.

**Xong khi:** có ví dụ input/output JSON hợp lệ và không hợp lệ; baseline test offline được ghi lại; các ca cần API thật được đánh dấu riêng. Không tự điền kết quả hoặc số đo chưa chạy.

### Task 2 — Tìm FAQ ứng viên không phụ thuộc intent

**Làm:** tách `FAQStore.candidates()` khỏi bộ lọc intent cũ; lấy ứng viên theo câu và metadata có sẵn, giới hạn số mục đưa Jev. Gắn lý do `no_candidate` nếu không tìm được; Jev vẫn được gọi để xét mức liên quan. Kiểm riêng các cặp dễ nhầm: hai xe khác nhau, có/không, giá gồm/chưa gồm pin, 1/2 pin, vùng giá, câu có ngân sách, `=20 km/h` so với `<20 km/h` và `-20km/h` mơ hồ. Retrieval chỉ đề cử, không quyết định hit; không dùng đáp án cố định của ngân sách này cho ngân sách khác.

**File dự kiến:** `storage.py`, test lưu/tìm FAQ; có thể bổ sung metadata trong bản ghi mới sau khi hợp đồng ở Task 1 chốt.

**Xong khi:** câu tương đương trong tập đánh giá xuất hiện trong ứng viên; câu khác điều kiện có thể xuất hiện nhưng chưa bao giờ được trả thẳng; DB mặc định và `faq_view.md` vẫn đọc được. Nếu recall kém, ghi số đo trước khi chọn thêm embedding/hybrid retrieval.

### Task 3 — Đổi Jev thành cổng xét FAQ và mức liên quan

**Làm:** thay request `JevClient.decide()` bằng schema chọn key ứng viên hoặc `none` cùng `related / unrelated / uncertain`; không hỏi message type/intent. Jev chạy kể cả khi không có ứng viên để xét mức liên quan. Code kiểm key thuộc ứng viên, confidence, TTL, fingerprint, source ID, xe, pin, vùng, phủ định, đại lượng/đơn vị/toán tử và điều kiện làm đổi đáp án. Quyết định mâu thuẫn (chọn FAQ nhưng đánh giá ngoài chủ đề) hoặc điều kiện mơ hồ như `-20km/h` phải chặn FAQ hit. Khi trượt, đi FAQ miss; tạm giữ backend trả lời cũ để đo riêng thay đổi Jev.

**File dự kiến:** `providers.py`, `logic.py`, test FAQ gate, `main.py` cho trace mới.

**Xong khi:** FAQ hit đúng trả từ cache mà không gọi AI viết; gần nghĩa nhưng sai điều kiện đi miss; Jev lỗi/không chắc không từ chối nhầm; trace cho thấy `candidate`, `selected_key`, `relevance`, `validation_result`. Không có lối dùng FAQ chỉ dựa vào confidence của Jev.

### Task 4 — Định tuyến theo quyết định đã kiểm

**Làm:** FAQ hit hợp lệ trả ngay; câu rõ ràng ngoài chủ đề nhận lời từ chối ngắn; câu liên quan hoặc Jev chưa chắc nhưng không hit chuyển AI. Không đồng nhất “không có FAQ” với “ngoài chủ đề”. Giữ backend cũ sau nhánh AI trong task này để kiểm riêng router.

**File dự kiến:** `logic.py`, `main.py` cho trace, test định tuyến.

**Xong khi:** mọi nhánh và trường hợp Jev lỗi có test; “lương tôi 8 triệu/tháng” trong ngữ cảnh mua xe không bị chặn chỉ vì thiếu FAQ.

### Task 5 — AI hiểu câu hỏi khi FAQ miss

**Làm:** thay `WriterClient.interpret()` trả danh sách intent bằng planner trả `QueryFrame`. Prompt cho AI hiểu một hay nhiều ý, hồ sơ, mức liên quan còn chưa chắc và vai trò của số tiền: ngân sách mua xe, thu nhập tháng, tiền trả trước, mức góp tối đa/tháng. Code kiểm JSON/schema, độ dài/số ý, entity, giá trị, dấu, toán tử, đơn vị và vai trò với câu gốc/slot; không nhận fact hoặc source ID do AI tạo. Nếu AI xác định ngoài chủ đề, trả lời theo phạm vi hỗ trợ; nếu chưa rõ ý, tạo câu hỏi làm rõ ngắn và giữ câu đang chờ trong phiên; lượt sau ghép ngữ cảnh. Không lưu câu hỏi chờ làm rõ thành FAQ. Với `-20km/h` đứng một mình, hỏi lại thay vì tự chọn nghĩa.

**File dự kiến:** `providers.py`, module schema/validation mới, `logic.py`, test provider giả lập và chuỗi nhiều lượt.

**Xong khi:** các ca `gợi ý`, `các loại xe evo`, `Amio khác Amio S như nào`, “lương 8 triệu/tháng”, “ngân sách 8 triệu”, giá âm, `-20km/h` và câu nhiều ý đi qua QueryFrame hoặc hỏi làm rõ. Không thêm quy tắc riêng cho từng số tiền/câu mẫu. Nếu planner trả xe/số/điều kiện không kiểm được, hệ thống không tra theo dữ kiện đó.

### Task 6 — Thực thi QueryFrame bằng Data v4

**Làm:** tạo lớp thực thi chung nhận operation + entity IDs + field/filter, dùng các hàm fact hiện có trong `data_source.py`. `list` truy vấn catalog; `compare` đối chiếu cặp fact cùng điều kiện; `recommend` lọc theo hồ sơ đã xác nhận; `lookup` lấy fact đúng trường; `explain` chỉ dùng tài liệu nếu mức chứng cứ phù hợp. Trả EvidenceBundle gồm fact ID, text, source ID, xe, điều kiện, trạng thái `grounded/partial/no_evidence/needs_info`.

**File dự kiến:** `logic.py`, `data_source.py`, module executor/evidence mới và test tích hợp. Không sửa Data v4 để hợp thức hóa một câu trả lời.

**Xong khi:** cùng một QueryFrame cho kết quả xác định được; thiếu fact đúng điều kiện thì từ chối/hỏi thêm; không lấy giá vùng từ giá chung, sạc nhanh từ sạc thường, hoặc kết luận an toàn từ đoạn chỉ liên quan. Các kết quả hiện đúng trong CLI cũ không bị mất.

### Task 7 — Quy tắc gợi ý và trả góp theo tham số

**Làm:** mua trả thẳng cần **ngân sách mua xe tối đa hợp lệ** trước khi liệt kê xe; lọc giá mua gồm pin trong Data v4, không đề xuất xe vượt ngân sách. Nếu chỉ có ngân sách, gọi đó là lựa chọn **theo giá**, chưa kết luận phù hợp quãng đường. `monthly_income` không được dùng làm ngân sách. Với trả góp, kiểm kê điều khoản thực sự có trong Data v4; hỏi thông tin còn thiếu như tiền trả trước, mức góp tối đa/tháng hoặc kỳ hạn khi cần. Chỉ tính khi có công thức và điều khoản đã xác minh. Không suy khả năng được duyệt vay hoặc đặt tỷ lệ lương cố định. Kết quả gợi ý/tính theo tiền không thành FAQ chung.

**File dự kiến:** `logic.py`, `data_source.py`, schema/validation của QueryFrame, test chính sách và dữ liệu; không sửa Data v4.

**Xong khi:** ngân sách 8/15/20 triệu dùng cùng một thao tác lọc mà không tạo ba FAQ; thiếu ngân sách thì hỏi trước khi liệt kê; lương 8 triệu/tháng không biến thành ngân sách; thiếu điều khoản trả góp thì nêu rõ chưa tính được.

### Task 8 — AI viết câu chuẩn và đáp án có kiểm

**Làm:** model nhận QueryFrame và EvidenceBundle, đề xuất `canonical_question` cùng `answer_parts`; code kiểm câu chuẩn không chứa hồ sơ/PII và kiểm từng phần đáp án với xe, số, điều kiện, phủ định và source ID. Code tự gắn citation. Với `no_evidence`, AI chỉ được diễn đạt thiếu dữ liệu/hỏi thêm. Nếu model lỗi hoặc đầu ra không qua kiểm, dùng câu an toàn từ code và ghi rõ trong trace.

**File dự kiến:** `providers.py`, `composition.py`, `logic.py`, test bộ kiểm.

**Xong khi:** một FAQ miss có chứng cứ cho câu tự nhiên được model viết và qua kiểm; câu bịa số/xe/nguồn bị từ chối; chỉ câu chuẩn và đáp án công khai, dùng lại được mới đủ điều kiện xét lưu FAQ. Đo tỷ lệ `writer.applied`, không coi `writer.called` là thành công.

### Task 9 — Lưu FAQ an toàn và xử lý bản ghi cũ

**Làm:** tạo version/schema FAQ mới hoặc khóa v3 từ QueryFrame và fingerprint Data v4; chỉ lưu câu chuẩn công khai, điều kiện làm đổi đáp án, answer_parts đã kiểm và nguồn. Hồ sơ phiên, thu nhập, ngân sách, tiền trả trước, mức góp, câu hỏi chờ làm rõ và kết quả gợi ý/tính theo tham số không thành FAQ dùng chung. Kiểm kê bản ghi cũ trước khi quyết định có dùng lại; mặc định bản ghi chưa được xác nhận an toàn thì không được hit, nhưng vẫn giữ trên đĩa để xem. Bảo toàn TTL 30 ngày và file `state/faq_view.md` tự cập nhật.

**File dự kiến:** `storage.py`, `logic.py`, test migration/TTL/privacy, tài liệu README.

**Xong khi:** FAQ tĩnh hỏi lại được hit; thay xe/điều kiện/nguồn thì miss; câu hỏi chờ làm rõ và kết quả theo tiền không tạo FAQ; bản ghi cũ không vô tình được dùng sai; file Markdown hiển thị đúng SQLite.

### Task 10 — Đánh giá toàn luồng và chuyển hẳn runtime

**Làm:** chạy test gốc và acceptance offline; chạy tập holdout chưa dùng để viết quy tắc; kiểm live trên câu công khai và các ca cá nhân chỉ khi đã được phép gửi qua API. Ghi đúng/sai theo FAQ hit, mức liên quan, từ chối nhầm, QueryFrame, nguồn, câu trả lời, số API call, độ trễ và chi phí. Sau khi đường mới đạt tiêu chí, bỏ bộ phân loại Jev cũ và các nhánh vá riêng không còn cần; cập nhật `LOGIC_AND_JEV.md`, README và tài liệu thiết kế để chỉ còn một mô tả runtime.

**File dự kiến:** acceptance/evaluation, `logic.py`, `providers.py`, `offline_rules.py`, tài liệu; chỉ xóa code cũ sau khi test mới chứng minh đường thay thế hoạt động.

**Xong khi:** các ca đã đúng không hồi quy, các lỗi người dùng báo được xử lý theo cùng một cơ chế, không có fact không nguồn, FAQ sai điều kiện hoặc kết quả theo tiền dùng lại sai; số đo mới được ghi rõ. Chưa có ngưỡng số học cho latency/chi phí trước baseline thực tế.

## 4. Cách làm từng bước

1. Chỉ mở **một task** tại một thời điểm trên checkout hiện tại; không tạo nhánh/backup hay sửa Data v4 nếu người dùng không yêu cầu.
2. Trước task đó: đọc `WORK_STATUS.md`, đối chiếu code thực tế, nêu rõ file sẽ đụng và kiểm thử cần chạy.
3. Sau task đó: chạy đúng test liên quan và các bất biến có nguy cơ hồi quy, cập nhật `WORK_STATUS.md` với kết quả thật, file đổi, vấn đề còn lại và task kế tiếp. Trình bày một ví dụ input/output nếu có thay đổi hành vi.
4. Dừng để người dùng xem rồi mới thực hiện task tiếp theo. Không gọi API live chứa thông tin cá nhân mới nếu chưa có sự cho phép tương ứng.

**Task đầu tiên khi được yêu cầu triển khai:** Task 1, hợp đồng + baseline. Chưa thay Jev hay luồng trả lời ở task đó.
