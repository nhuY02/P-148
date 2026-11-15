# Thiết kế luồng AI chat P-148: Jev, FAQ tự tích lũy và tư vấn xe

**Trạng thái:** Bản thiết kế gốc để đối chiếu; một phần đã triển khai trong `chat_cli_lab`, một phần còn là đề xuất. Hành vi runtime hiện tại được mô tả tại [`chat_cli_lab/LOGIC_AND_JEV.md`](../chat_cli_lab/LOGIC_AND_JEV.md). Đừng coi mọi bước bên dưới là code đã chạy.
**Ngày tổng hợp:** 2026-10-10.
**Phạm vi nguồn trả lời:** chỉ dữ liệu P-148. Model có thể phân tích và diễn đạt, nhưng không được dùng kiến thức bên ngoài làm chứng cứ về xe, giá hoặc chính sách.

## 1. Các quyết định đã chốt

| Yêu cầu | Cách xử lý | Lý do |
| --- | --- | --- |
| Mọi lời nhắn đều đi qua Jev | Một lượt gọi Jev cho mỗi tin nhắn; không trả FAQ trước Jev | Tránh dùng nhầm FAQ khi hai câu gần chữ nhưng ngược ý hoặc phụ thuộc ngữ cảnh |
| Jev làm gì | Chọn nhãn ý định, loại lời nhắn, mức thiếu thông tin, nhiều ý hỏi và ứng viên FAQ | Jev trả quyết định có kiểu và xác suất, không sinh câu văn hay số tiền tùy ý |
| Code làm gì | Giải xe đang xem, đọc số tiền/đơn vị, phủ định, phép so sánh, lọc/xếp hạng xe, tính toán và kiểm tra điều kiện | Dữ kiện xác định được bằng code cần kiểm tra được và chạy rẻ |
| AI viết làm gì | Tách câu nhiều ý/mơ hồ, tạo câu chuẩn hóa chưa có mẫu, viết câu trả lời tự nhiên từ chứng cứ P-148 | Chỉ dùng khi phải tạo hoặc diễn đạt nội dung mới |
| FAQ tự sinh | Lưu/cập nhật ngay sau lượt xử lý; dùng lại nếu cùng ý, cùng điều kiện và nguồn còn hợp lệ | FAQ là bộ nhớ dẫn xuất, không phải dữ liệu nguồn |
| Không đủ dữ liệu | Vẫn lưu câu hỏi cùng trạng thái thiếu chứng cứ, không lưu một sự thật do AI đoán | Giữ khả năng nhận ra câu lặp mà không bịa đáp án |
| Hết hạn FAQ | Chỉ FAQ tự sinh bị xóa sau 30 ngày kể từ lần hỏi tương đương cuối | Dữ liệu gốc và phiên chat có vòng đời riêng |
| Lịch sử chat | Mặc định chỉ giữ ngữ cảnh phiên có thời hạn; không giữ transcript lâu dài mặc định | Đủ hiểu câu nối tiếp mà không tích trữ hội thoại vô hạn |
| Thiếu thông tin mua xe | Cho 1–3 gợi ý sơ bộ từ catalog, nêu giả định và hỏi thêm một điều có ích; khách vẫn có thể chọn xe ngay | Không bắt khách hoàn tất bảng câu hỏi trước khi xem lựa chọn |
| “Train” khi test | Tự tăng kho FAQ chuẩn hóa từ câu hỏi thử và nguồn P-148 | Đây là học qua dữ liệu truy xuất, không phải tự đổi trọng số Jev/LLM |

**Giới hạn dữ liệu hiện tại:** P-148 có catalog xe và thông tin sản phẩm; chưa có bộ thống kê giao dịch đã hoàn tất theo nhóm người mua. Vì vậy chỉ nói “gợi ý dựa trên nhu cầu đã cung cấp”, không nói “người giống bạn thường mua xe này”. Lead/đặt cọc hiện bắt đầu ở trạng thái chờ duyệt, không phải giao dịch mua đã hoàn tất.

## 2. Thành phần dùng ở đâu

| Thành phần | Đầu vào | Việc làm và đầu ra | Vì sao đặt ở đây |
| --- | --- | --- | --- |
| Giao diện chat | Lời nhắn, thao tác chọn xe | Gửi conversation ID; hiển thị câu trả lời, nguồn, gợi ý xe, nút xem xe/tiếp tục mua | Khách thấy được lý do và chủ động đi tiếp |
| Kho phiên | Conversation ID và tin nhắn | Trạng thái xe đang xem, sở thích đã nói, giả định tạm, vài lượt gần nhất, thời hạn phiên | Giải “xe này” và câu nối tiếp; không phải FAQ chung |
| Bộ tách dữ kiện bằng code | Tin nhắn + ngữ cảnh phiên | Mẫu xe từ alias/catalog, số tiền, đơn vị, địa phương, phủ định, trên/dưới, bản pin, ngày hiệu lực | Giữ các chi tiết có thể đảo nghĩa đáp án |
| Bộ tìm ứng viên FAQ | Tin nhắn + dữ kiện đã tách | Vài mẫu FAQ gần nghĩa; **chưa dùng để trả lời** | Đưa ứng viên ngắn cho Jev, không gửi cả kho FAQ |
| Jev | Tin nhắn, ngữ cảnh ngắn, ứng viên FAQ | Các nhãn Choice/Noul/Score và độ tin cậy trong **một lượt gọi** | Điều hướng mọi tin nhắn trước khi quyết định dùng FAQ |
| Bộ chuẩn hóa và kiểm FAQ | Nhãn Jev + dữ kiện code + ứng viên | Câu hỏi chuẩn hóa, khóa ý hỏi, kiểm tương đương và điều kiện | Jev có thể chọn sai; code không cho ghép hai câu trái nghĩa |
| Nguồn P-148 | Intent + mẫu xe + điều kiện | Catalog structured cho giá/thông số; RAG cho tài liệu dài; operational cho phí/chính sách/trạng thái | Dữ liệu gốc là nguồn chứng minh |
| Bộ gợi ý xe | Catalog + điều kiện khách đã xác nhận | Lọc điều kiện cứng, xếp hạng các mẫu còn lại, trả lý do và nguồn | Không cần lịch sử người mua để bắt đầu |
| AI viết | Câu hỏi nguyên tử + vài chứng cứ liên quan | Câu trả lời tiếng Việt hoặc câu hỏi làm rõ; mỗi mệnh đề thực tế gắn nguồn | Không gửi toàn bộ catalog, FAQ hay lịch sử vào prompt |
| Bộ kiểm chứng | Đáp án + nguồn và phiên bản | Chặn mệnh đề không được nguồn hỗ trợ, nguồn sai xe/cấu hình, lời khẳng định an toàn quá mức | FAQ sai nếu tự lưu sẽ lan sang nhiều khách |
| Kho FAQ dẫn xuất | Câu chuẩn hóa + đáp án/trạng thái + nguồn | Upsert, đếm lượt hỏi, làm mới 30 ngày, vô hiệu khi nguồn đổi | Tiết kiệm AI ở lượt hỏi sau |
| Luồng yêu cầu mua | Mẫu xe được khách chọn + thông tin cần thiết | Xem xe, yêu cầu tư vấn/đặt cọc/trả góp và xác nhận bởi hệ thống/nhân viên | Không coi im lặng hoặc click xem là mua xong |

**Hiện trạng thư mục P-148 này:** catalog ở data_v4/structured/vehicles.json, tài liệu ở data_v4/rag/, quy tắc nguồn ở data_v4/rules/source_of_truth.json và bộ xếp hạng xe ở src/tools/recommendation.py. src/models/conversation.py đã định nghĩa Conversation/Message nhưng src/api/endpoints/chat.py hiện chỉ có TODO, chưa có luồng chat hoàn chỉnh để gắn Jev/FAQ. Endpoint lead ở src/api/endpoints/leads.py tạo trạng thái pending_review. Các bước bên dưới là thiết kế đề xuất, chưa phải hành vi runtime hiện tại.

## 3. Hợp đồng dữ liệu giữa các bước

### 3.1. Ngữ cảnh phiên

~~~json
{
  "conversation_id": "<ID phiên>",
  "current_vehicle_id": "<ID xe đang xem hoặc null>",
  "confirmed_profile": {
    "budget_vnd": null,
    "daily_km": null,
    "purpose": null,
    "charging_access": null
  },
  "assumptions": [],
  "recent_turns": "<vài lượt gần nhất>",
  "expires_at": "<thời điểm hết phiên>"
}
~~~

Trường confirmed_profile chỉ chứa điều khách thực sự nói rõ hoặc xác nhận. Ví dụ “tôi là học sinh” không tự biến thành ngân sách thấp, tuổi cụ thể, điều kiện lái xe hay quãng đường đi học. Nếu tạm hiểu mục đích là đi học, ghi trong assumptions và nói rõ với khách.

### 3.2. Quyết định của Jev và dữ kiện do code ghép vào

Jev chỉ chọn trong nhãn khai báo trước, ví dụ message_type = question | purchase_intent | profile_update | greeting | out_of_scope; intent = price | range | charging | safety | recommendation | policy | other; needs_clarification và multi_intent là quyết định có/không; faq_candidate là một ID ứng viên hoặc none. Không ép Jev tạo chuỗi câu hỏi hoặc số tiền mới.

~~~json
{
  "jev": {
    "message_type": "question",
    "intent": "budget_fit",
    "multi_intent": false,
    "needs_clarification": false,
    "faq_candidate": "faq_123_or_none",
    "confidence": "<giá trị trả về từ Jev>"
  },
  "code_slots": {
    "vehicle_id": "XE_01",
    "budget_vnd": 20000000,
    "comparison": "within_budget",
    "negated": false
  }
}
~~~

Ví dụ trên là **schema minh họa**, không phải kết quả đã chạy Jev. Ngưỡng độ tin cậy phải chọn từ ca tiếng Việt P-148 đã gán nhãn. Nếu Jev không chắc, dữ kiện xung đột hoặc intent mới ngoài danh sách, chuyển sang AI tách ý hoặc hỏi lại; không ép dùng một FAQ gần nghĩa.

### 3.3. Một mục FAQ dẫn xuất

~~~json
{
  "canonical_key": "<hash của ý định và điều kiện đã chuẩn hóa>",
  "canonical_question": "Xe {vehicle_id} có tài liệu xác nhận khả năng chống cháy không?",
  "intent": "fire_safety",
  "required_slots": ["vehicle_id"],
  "answer_mode": "static_or_computed",
  "answer_status": "grounded_or_partial_or_no_evidence_or_needs_info",
  "answer_parts": [],
  "source_refs": [
    {
      "source_id": "<ID nguồn P-148 thật>",
      "source_version": "<phiên bản>",
      "supported_claim": "<mệnh đề đúng với nguồn>"
    }
  ],
  "hit_count": 1,
  "last_asked_at": "<UTC>",
  "expires_at": "<last_asked_at + 30 ngày>"
}
~~~

Chỉ lưu ID và phiên bản nguồn, không sao chép toàn bộ tài liệu vào từng FAQ. Không đưa FAQ tự sinh vào tập nguồn gốc để AI trích một lời AI cũ như tài liệu độc lập. Câu hỏi có biến số như “Ngân sách {budget_vnd} có phù hợp với {vehicle_id} không?” lưu **một mẫu**, rồi tính lại từ giá hiện hành; không tạo một dòng cho mỗi mức tiền.

## 4. Luồng xử lý một tin nhắn: thứ tự bắt buộc

### Bước 0 — Đồng bộ nguồn P-148

- Đọc catalog, tài liệu RAG và dữ liệu vận hành theo phiên bản/độ hiệu lực. Gắn source ID, loại xe/cấu hình và ngày xác minh cho từng chứng cứ.
- Khi nguồn đổi, đánh dấu FAQ liên quan stale; câu FAQ chưa hết 30 ngày vẫn không được dùng nếu nguồn của nó đổi.
- Không dùng kết quả do FAQ tự sinh làm nguồn cấp cao hơn catalog/tài liệu gốc.

### Bước 1 — Nhận tin và khôi phục ngữ cảnh

- Input: message, conversation ID, session token hoặc tài khoản.
- Xác minh quyền truy cập phiên; tải xe đang xem, dữ kiện khách đã xác nhận, giả định tạm và vài lượt gần nhất.
- Nếu “xe này” có thể chỉ nhiều xe, ghi thiếu entity và hỏi rõ; không tự chọn xe mới nhất theo cảm tính.
- Đầu ra: TurnContext ngắn. Không gửi toàn bộ lịch sử 100 câu cho mọi lượt AI.

### Bước 2 — Tách dữ kiện bằng code và tìm ứng viên FAQ

- Chuẩn hóa chữ hoa/thường, khoảng trắng, alias mẫu xe; giữ nguyên từ phủ định, số tiền, phép so sánh, địa phương, thời gian và cấu hình pin.
- Ví dụ “Xe nào có ABS?” khác “Xe nào không có ABS?”; “trên 20 triệu” khác “dưới 20 triệu”.
- Tìm tối đa vài FAQ gần nghĩa theo từ khóa/ý định và metadata. Đây chỉ là **ứng viên**, chưa trả khách.
- Hash nguyên câu chỉ nhận ra câu giống hệt chữ; hash khóa chuẩn hóa chỉ dùng sau khi đã hiểu ý. Tìm gần nghĩa cần thêm so khớp ngữ nghĩa và kiểm điều kiện.

### Bước 3 — Gọi Jev một lần cho mọi tin nhắn

- Gửi message, ngữ cảnh thật sự cần, dữ kiện code và một số ít ứng viên FAQ; không gửi toàn bộ phiên, catalog hoặc tất cả FAQ.
- Jev trả các nhãn định sẵn: loại lời nhắn, nhóm ý định, có nhiều ý không, thiếu thông tin không, ứng viên FAQ nào có thể tương đương. Có thể hỏi nhiều quyết định typed trong cùng một request.
- Jev **không** chứng minh nguồn, không viết câu trả lời, không tự trích số tiền và không đảm bảo phán đoán đúng. Code kiểm tra mọi điều kiện trước khi hành động.
- Đây là lựa chọn sản phẩm đã chốt: mọi tin đi qua Jev, kể cả FAQ lặp. Đổi lại có thêm một lượt gọi và độ trễ ở cache hit; chỉ xem xét đường bỏ qua Jev nếu sau này người dùng đổi quyết định.

### Bước 4 — Phân nhánh lời nhắn và chuẩn hóa câu hỏi

- Profile update thuần (“Tôi là học sinh”): cập nhật ngữ cảnh phiên; không tạo FAQ chung.
- Ý định mua còn rộng (“Tôi muốn mua xe”): tạo mẫu câu hỏi tư vấn với trạng thái needs_info, nhưng vẫn cho gợi ý sơ bộ ở Bước 7.
- Câu hỏi một ý: tạo QuestionUnit gồm intent, entity, các điều kiện thay đổi đáp án, câu chuẩn hóa, nguồn cần tìm.
- Câu nhiều ý: AI tách thành các QuestionUnit nguyên tử trong một lượt phân tích; mỗi ý tra FAQ và nguồn riêng. Không ép một FAQ trả lời cả ba ý.
- Câu mơ hồ quan trọng: hỏi một điểm cần thiết. Hỏi lại không bắt khách khai toàn bộ hồ sơ.

### Bước 5 — Quyết định có được dùng FAQ không

Một ứng viên chỉ được dùng nếu **đồng thời**:

1. Cùng ý định và cùng câu hỏi thực chất; Jev không báo mơ hồ/xung đột.
2. Khớp xe, phiên bản, pin, địa phương, thời gian và mọi điều kiện làm đổi đáp án. Trường ngân sách được xử lý bằng mẫu có biến và tính lại, không dùng số cũ.
3. Khớp phủ định, phép so sánh, tiêu chí chọn/lọc. Nếu không chắc hai câu có cùng đáp án, coi là miss.
4. Bản ghi chưa hết hạn 30 ngày, source ID còn tồn tại, phiên bản nguồn khớp, trạng thái đáp án phù hợp.

Nếu hit, lấy answer_parts và nguồn gốc để ghép đáp án. FAQ không thay thế nguồn. Nếu câu hỏi nhiều ý chỉ hit một số ý, các ý còn lại đi Bước 6. Mục no_evidence/needs_info có thể dùng lại để nhận diện câu, nhưng khi nguồn P-148 được cập nhật phải thử tìm lại.

### Bước 6 — Tìm chứng cứ cho phần chưa có FAQ

- Giá, thông số, cấu hình và điều kiện lọc: tra structured catalog bằng mã xe/trường. Không dùng RAG để đoán một con số catalog đã có.
- Chính sách, bảo hành, quy trình: tra vài đoạn RAG đúng xe/chủ đề và ngày hiệu lực.
- Phí, khuyến mãi, dịch vụ vận hành: tra operational data đúng phạm vi và ngày.
- Gắn cho mỗi QuestionUnit trạng thái direct_evidence, related_only, no_evidence hoặc conflict.
- Với “xe này có chống cháy không?”: thông tin về quản lý nhiệt pin nếu có chỉ là **liên quan**; không đủ để kết luận xe “chống cháy”. Nếu không có chứng cứ trực tiếp, trả lời giới hạn này và dẫn nguồn chỉ cho mệnh đề mà nguồn thực sự nói.
- Nếu không có bất kỳ nguồn liên quan nào, nói “P-148 hiện chưa có dữ liệu để xác nhận”, không dựng citation giả.

### Bước 7 — Nhánh tư vấn xe khi còn thiếu thông tin

- Dùng mọi điều khách **đã xác nhận** làm điều kiện cứng: ví dụ ngân sách tối đa và quãng đường thực tế. Không tự điền ngân sách hoặc chỗ sạc.
- Lọc xe đang được phép gợi ý trong catalog; xếp hạng theo các đặc điểm đã biết như giá, tầm hoạt động, thời gian sạc và mục đích. Nếu ít thông tin, cho 1–3 lựa chọn đa dạng thay vì tự xưng có một xe “phù hợp nhất”.
- Trình bày “gợi ý sơ bộ dựa trên X; đang tạm giả định Y; chưa biết Z”. Mỗi dữ kiện xe nêu ra phải có nguồn catalog/tài liệu.
- Giao diện cho hai lối: **xem/chọn xe và tiếp tục yêu cầu mua** hoặc **chưa phù hợp**. Nếu chưa phù hợp, hỏi một thông tin có khả năng đổi thứ hạng cao nhất (ví dụ ngân sách); cập nhật phiên rồi xếp hạng lại.
- “Quá đắt” nghĩa là tăng ưu tiên giá thấp trong phiên, **không** tự gán một ngân sách số. “Tối đa 20 triệu” là điều kiện cứng mới.
- Không suy từ im lặng hoặc click xem thành hài lòng/mua hàng. Luồng hiện hành tạo lead pending_review; chỉ gọi là mua hoàn tất khi có quy trình giao dịch và xác nhận thật.

### Bước 8 — Viết và kiểm chứng đầu ra

- Câu đơn giản có thể dùng mẫu câu; câu mới hoặc nhiều ý dùng AI viết từ vài chứng cứ đã chọn. Lượt AI viết cho câu mới có thể xuất cả canonical_question và answer trong **cùng một lần gọi**, không tạo cuộc gọi riêng chỉ để chuẩn hóa.
- Gắn nguồn ngay cạnh từng mệnh đề về giá/thông số/chính sách. Tính toán nêu đầu vào, điều kiện và nguồn.
- Bộ kiểm chứng đối chiếu xe/cấu hình, số liệu, source ID/phiên bản và mức bằng chứng. Không biến related_only thành khẳng định “có/không” tuyệt đối.
- Nếu kiểm chứng không đạt, sửa hoặc hạ xuống câu trả lời có giới hạn; không lưu đáp án lỗi vào FAQ.

### Bước 9 — Trả lời, cập nhật phiên và tự tích lũy FAQ

- Trả lời khách cùng nguồn và lựa chọn tiếp theo. Sau đó upsert từng QuestionUnit dùng chung theo canonical_key, tăng hit_count, đặt last_asked_at và expires_at = lần hỏi cuối + 30 ngày.
- FAQ grounded dùng ngay từ lượt kế tiếp nếu nguồn còn hợp lệ. FAQ partial/no_evidence lưu trạng thái thật, không được giới thiệu như đáp án đầy đủ.
- Câu từ chối gợi ý, thông tin cá nhân, số điện thoại, lời chào và ý ngoài phạm vi không đổ vào FAQ dùng chung.
- Nếu lưu FAQ lỗi, câu trả lời hiện tại vẫn có thể hiển thị nếu đã kiểm chứng, nhưng không tuyên bố hệ thống đã học được FAQ đó.

## 5. Vòng đời lưu trữ

### FAQ dùng chung

- Bảng thường riêng cho FAQ dẫn xuất, unique theo canonical_key; upsert nguyên tử để hai khách hỏi đồng thời không tạo bản trùng.
- 30 ngày tính từ **lần hỏi tương đương gần nhất**. Khi đọc đã quá hạn, coi là miss ngay; tác vụ dọn theo lô xóa sau.
- Nguồn đổi thì vô hiệu FAQ ngay, không chờ hạn 30 ngày. Tài liệu P-148 gốc không bị xóa bởi tác vụ này.
- Lưu câu chuẩn hóa, vài điều kiện, đáp án ngắn hoặc mẫu tính toán, source IDs/versions, thời gian và bộ đếm; không lưu cả transcript/chunk vào từng hàng.
- FAQ có biến (ngân sách, địa phương, thời gian) là mẫu dùng chung; giá trị riêng và câu trả lời tính toán được tạo từ dữ liệu hiện hành.
- Chỉ thêm vector/embedding cho FAQ khi đo thấy tìm kiếm khóa và top-k không đủ; không cần một vector cho mọi câu ở giai đoạn test.

### Ngữ cảnh phiên chat

- Trình duyệt giữ conversation ID trong sessionStorage; backend giữ ngữ cảnh trong **bảng thường hoặc cache có thời hạn**, theo conversation ID. Không dùng SQL TEMP TABLE vì nó gắn với kết nối DB, không gắn với người mua.
- Mỗi lượt hợp lệ cập nhật last_active_at. Ví dụ thời hạn 30 phút không hoạt động; đây là tham số cần chốt khi triển khai, không phải mốc 30 ngày của FAQ.
- Khách bấm “Kết thúc/Xóa chat” thì xóa phiên; đóng tab có thể không báo chắc cho server, nên tác vụ TTL vẫn phải dọn.
- AI chỉ đọc trạng thái đã xác nhận, bản tóm tắt ngắn và vài lượt cuối. Phiên dài không gửi 100 câu cũ vào mọi prompt.
- Mặc định không lưu transcript lâu dài. Nếu sau này có nút lưu tóm tắt hoặc lịch sử, phải thiết kế quyền xem/xóa và thời hạn riêng.
- Trong thư mục P-148 này, src/models/conversation.py đã có bảng Conversation/Message, còn src/api/endpoints/chat.py chưa triển khai luồng ghi/đọc hội thoại. Khi xây chat phải quyết định lưu phiên theo TTL như đề xuất và tránh mặc định giữ transcript lâu dài.

## 6. “Train” FAQ khi test và xử lý phản hồi

Trong tài liệu này, “train” nghĩa là **tích lũy Q&A chuẩn hóa có kiểm chứng trong kho FAQ**. Nó không đổi trọng số Jev hay model viết. Mỗi câu hỏi test có thể tạo một mục mới hoặc gia hạn mục cũ. Phản hồi “AI hiểu sai ý” được ghi thành ca đánh giá để sửa taxonomy, alias, quy tắc ghép và ngưỡng; không tự coi lời sửa của người test là sự thật về sản phẩm nếu không có nguồn P-148.

Có thể lưu feedback như predicted_intent, corrected_intent, matched_faq_id, source_refs, verdict và lý do. Dữ liệu test này tách khỏi thống kê khách mua thật. Click xem hoặc tạo lead chưa chứng minh một giao dịch mua; không dùng chúng để nói “người giống bạn thường mua X”.

## 7. Tối ưu token, thời gian và dung lượng

- **Jev mọi lượt:** một request ngắn có nhiều câu typed; không lặp gọi Jev cho từng ý. Đây là chi phí/độ trễ cố ý để kiểm tra ý trước FAQ.
- **Không gửi toàn bộ FAQ hoặc catalog cho AI:** tìm vài ứng viên bằng chỉ mục, sau đó gửi phần cần thiết. Nguồn structured đọc trực tiếp; RAG chỉ đưa vài đoạn đúng chủ đề.
- **Cache hit:** bỏ lượt AI viết, nhưng vẫn có thời gian Jev và kiểm nguồn. Cache miss mới dùng AI viết khi cần.
- **Chuẩn hóa trong cùng lượt tạo đáp án:** tránh một lượt AI chỉ để viết lại câu hỏi.
- **Dung lượng:** nếu giả sử trung bình một mục 1–3 KB dữ liệu thô, 10.000 mục khoảng 10–30 MB trước chỉ mục/overhead; đây là ví dụ, không phải số đo. Số mục tăng theo ý hỏi mới, không theo tổng số tin nhắn. Đo kích thước hàng và bảng thật khi triển khai.
- **Giá/độ trễ Jev:** TypeSafe công bố 0,042 USD/triệu input token và 70–500 ms trong điều kiện họ đo; không phải số đo trên P-148 hay mạng của người dùng. Ví dụ giả định 1.000 input token/lượt thì 100.000 lượt Jev khoảng 4,20 USD, **chỉ tính Jev**. Cần đo tổng Jev + tìm nguồn + AI viết + DB.
- **Điểm cần đo:** độ đúng nhãn Jev, tỷ lệ ghép FAQ sai, tỷ lệ đáp án không đủ nguồn, cache hit hợp lệ, p50/p95 thời gian từng nhánh, token/cost mỗi lượt, số FAQ mới/ngày và dung lượng bảng/index.
- Jev là quyết định có xác suất, không phải kiểm chứng sự thật. Ngưỡng dùng FAQ/đưa AI xử lý tiếp phải chọn trên tập câu hỏi tiếng Việt P-148 đã gán nhãn, đặc biệt các cặp phủ định và câu thiếu ngữ cảnh.

## 8. Kịch bản để đọc và kiểm thử thiết kế

| Khách nói | Jev/code cần nhận ra | Hành động đúng |
| --- | --- | --- |
| “Tôi là học sinh” | profile_update, chưa có yêu cầu xe rõ | Giữ trong phiên, hỏi khách cần tư vấn gì; không tạo FAQ cá nhân |
| “Tôi muốn mua xe” | purchase_intent, thiếu nhu cầu | Cho gợi ý sơ bộ nếu có cơ sở catalog; hỏi thêm một thông tin tùy chọn; không ép trả hết |
| “Tầm 20 triệu nên mua xe nào?” | recommendation, budget = 20 triệu | Lọc/xếp hạng catalog theo ngân sách; nguồn cho giá/thông số; mẫu FAQ có biến ngân sách |
| “Xe nào có ABS?” và “Xe nào không có ABS?” | Phủ định khác nhau | Hai điều kiện lọc khác; không dùng chung đáp án vì gần chữ |
| “Xe này có chống cháy không?” | Cần giải xe và kiểm khẳng định an toàn | Chỉ khẳng định khi có nguồn trực tiếp; nguồn liên quan chỉ hỗ trợ thông tin liên quan |
| “Xe A giá bao nhiêu, sạc bao lâu?” | Hai QuestionUnit | Tra hai FAQ/nguồn, trả từng ý với citation tương ứng |
| “Xe A giá bao nhiêu?” hỏi lại ngày 29 | FAQ tương đương, nguồn còn đúng | Gia hạn thêm 30 ngày từ lần hỏi mới, không tạo dòng thứ hai |
| Nguồn giá đổi ở ngày 5 | FAQ cũ stale | Đọc giá mới, tạo lại đáp án dù FAQ chưa hết hạn |
| Khách nói “quá đắt” sau gợi ý | Feedback sở thích trong phiên | Ưu tiên xe giá thấp hơn, không bịa ngân sách tối đa |
| Khách chọn “mua xe này” | Chọn mẫu rõ | Mở bước xác nhận/yêu cầu mua; hiện hệ thống tạo lead chờ duyệt, không tuyên bố mua xong |

## 9. Tiêu chí nghiệm thu trước khi dùng rộng

1. Không dùng chung FAQ cho câu khác phủ định, xe, cấu hình pin, loại giá, địa phương hoặc điều kiện ngân sách.
2. Câu nhiều ý có kết quả và nguồn riêng cho từng ý; thiếu một nguồn không làm bịa ý đó.
3. FAQ mới có nguồn được dùng ngay ở lượt sau; FAQ không nguồn chỉ trả trạng thái thiếu dữ liệu.
4. Nguồn đổi vô hiệu FAQ liên quan; 30 ngày không hỏi lại chỉ xóa FAQ tự sinh.
5. Lịch sử phiên hết hạn/xóa độc lập; FAQ chung không chứa dữ liệu riêng của khách.
6. Jev lỗi, thiếu độ tin cậy hoặc gặp intent chưa biết thì chuyển sang nhánh làm rõ/AI, không đoán FAQ.
7. Gợi ý thiếu thông tin nêu rõ giả định, cho phép chọn xe ngay, và chỉ hỏi thêm khi khách muốn cải thiện kết quả.
8. Đo trên câu hỏi test thật của P-148 trước khi kết luận Jev/FAQ làm nhanh hơn hoặc rẻ hơn.

## 10. Tài liệu tham chiếu

- Jev Choice/Noul/Score và khả năng hỏi nhiều quyết định trong một request: https://docs.typesafe.ai/introduction/quickstart
- Công bố giá/độ trễ và giới hạn benchmark Jev của nhà cung cấp: https://typesafe.ai/blog/introducing-system-one-models-and-jev
- PostgreSQL TEMP TABLE tồn tại theo DB session/connection: https://www.postgresql.org/docs/18/sql-createtable.html
- Sự kiện đóng/rời trang không phải tín hiệu luôn đáng tin cậy: https://developer.chrome.com/docs/web-platform/page-lifecycle-api
- P-148 thư mục chính: data_v4/structured/vehicles.json, data_v4/rag/, data_v4/rules/source_of_truth.json, src/tools/recommendation.py, src/models/conversation.py, src/api/endpoints/chat.py và src/api/endpoints/leads.py.

**Phần này là thiết kế tổng hợp để duyệt.** Các schema, mốc TTL phiên và thuật toán ghép FAQ là đề xuất; code hiện tại chưa triển khai Jev hoặc kho FAQ tự sinh.


