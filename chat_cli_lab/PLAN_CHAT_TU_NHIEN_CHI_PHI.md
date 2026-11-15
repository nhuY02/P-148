# Kế hoạch chat tự nhiên có chứng cứ và kiểm soát chi phí

Ngày lập: 2026-10-13. Trạng thái: code phần 19 đã sửa, chưa kiểm thử; các phần sau chưa triển khai.

## Mục tiêu và ranh giới

- Người dùng hỏi tự nhiên về xe, chào hỏi hoặc hỏi tiếp trong phiên; đáp án ngắn, đúng trọng tâm.
- Khẳng định về mẫu xe, giá, tính năng, chính sách và con số chỉ lấy từ Data v4 hoặc kết quả tool đã kiểm. Link lấy từ metadata nguồn; nguyên văn nguồn chỉ mở theo yêu cầu.
- Nếu chỉ có một phần chứng cứ, trả phần đó và hỏi đúng điều kiện còn thiếu. Không suy “phanh” thành ABS, tốc độ thành điều kiện lái xe, hay mẫu phù hợp từ hồ sơ thiếu tuổi/ngân sách.
- FAQ chỉ là cache công khai đã kiểm chứng; thông tin hồ sơ/phiên không vào FAQ. Jev chỉ phân loại intent; confidence Jev không phải độ đúng đáp án. Mask/rule trước Jev thuộc owner của leader.
- Dự toán dùng giá từng request ViLao do người dùng cung cấp (12 request: 10–15 ₫/request), nhưng phải đo tổng request và tiền của **mỗi lượt hỏi**. Trang thử bỏ FAQ là phép đo riêng, không đại diện tỷ lệ cache hit của luồng thường.

## Các lỗi đã thấy trong code

1. `source_context.py` tự mở toàn bộ corpus khi planner trả `related_only|none|out_of_scope`, read ID sai, tool sai hoặc lần mở thứ hai vẫn thiếu. Một câu có thể gọi planner tối đa ba lượt; payload full đã xuất hiện trong billing ở mức 40–73K input token.
2. `related_only` trộn “không có fact chứng minh” với “có fact hữu ích nhưng thiếu điều kiện”. `logic.py` chặn Writer chung và thêm ngoại lệ riêng cho câu học sinh/so sánh xe xăng.
3. Writer hiện phải trả đủ từng part, nên việc rút gọn có thể bị verifier từ chối; fallback dễ quá ngắn hoặc quá dài. AI chọn tài liệu chung có thể dẫn đến nguồn không trả lời câu hỏi.
4. `smalltalk` dùng code/template, Jev thấp ngưỡng dừng ở câu hỏi chung; cách này không đạt mong muốn trò chuyện tự nhiên. Thay đổi này cần cập nhật hợp đồng Jev/FAQ đang viết trong spec/task 04.
5. UI `/api/full` luôn đặt `require_jev=True`, nên bỏ FAQ; không dùng chi phí ở đó để suy chi phí production có cache. Tool đang tắt trên luồng thử, nên câu đòi tính toán chưa thể hoàn chỉnh.

## Hợp đồng câu trả lời tự nhiên cần triển khai

Đây là hành vi đích cho mọi câu hỏi, không tạo một template riêng cho ABS hoặc học sinh. AI hiểu câu hỏi và chọn cách diễn đạt; code quyết định chứng cứ nào được phép dùng và kiểm kết quả. Jev chỉ là intent hint. Trạng thái nguồn `direct|related_only|none` của planner vẫn giữ trong trace, nhưng không được dùng một mình làm nội dung trả khách.

### Dữ liệu đưa cho bước viết

`question` gốc, ngữ cảnh phiên liên quan, `intent_hint`, tối đa một shortlist các record đã mở đầy đủ, và `coverage` của bước tìm nguồn. Mỗi record gồm ID, text, mẫu xe, field, điều kiện và source IDs/URL. `coverage` ghi phạm vi đã tìm: xe nào, thuộc tính nào, nguồn có được kiểm hết hay chỉ một phần, fact xác nhận có/không và phần chưa biết. Preview trong index không được coi là fact. Kết quả tìm rỗng chỉ cho phép nói “chưa tìm thấy thông tin xác nhận trong dữ liệu đã tra”; không cho phép nói “không xe nào có” hoặc tự suy ra `false` từ `unknown`.

### Đầu ra có cấu trúc từ AI

Đề xuất hợp đồng nội bộ (không in JSON này cho khách):

```json
{
  "answer_state": "direct|partial|no_evidence|clarify|social",
  "claims": [{"text": "một ý ngắn", "evidence_ids": ["ID nguồn đã mở"]}],
  "limitation": "điều chưa được dữ liệu xác nhận, hoặc null",
  "follow_up": "một câu hỏi cần thiết, hoặc null"
}
```

Code chỉ hiển thị claim có evidence ID hợp lệ, đúng xe/điều kiện/số/đơn vị/phủ định. `limitation` mô tả **giới hạn tìm kiếm đã được code xác nhận**, không chứa fact sản phẩm do AI đoán. `follow_up` không được lặp câu hỏi đã đủ thông tin. Link được gắn từ metadata record đã dùng, gộp URL trùng; nguồn không chứng minh claim không xuất hiện. Không hiển thị `route`, `intent_probability` hoặc source IDs trong đáp án thường; trace chỉ ở trang thử.

### Quy tắc diễn đạt theo trạng thái

| Trạng thái | Cách trả cho khách | FAQ |
|---|---|---|
| `direct` | Trả ý chính trong 1–3 câu, fact nào có nguồn gắn link fact đó. | Chỉ lưu khi public, scope và replay được. |
| `partial` | Nêu fact hữu ích đã kiểm, nói rõ điều chưa đủ, hỏi thêm tối đa một câu để chốt. | Không lưu nếu phụ thuộc hồ sơ/phiên. |
| `no_evidence` | Nêu chính xác điều data chưa xác nhận; không liệt kê tài liệu chung không liên quan; không đổi thiếu thông tin thành phủ định. | Không lưu như fact. |
| `clarify` | Hỏi đúng một điểm mơ hồ cần giải quyết, dùng tên xe/chủ đề người dùng đã nêu. | Không lưu. |
| `social` | Trả lời thân thiện, ngắn; không cần nguồn nếu không có fact sản phẩm. | Có thể dùng lời chào AI đã tạo sẵn để tiết kiệm, không lưu hồ sơ. |

### Ví dụ đầu ra mong muốn

- “Xe nào có ABS?” khi coverage đã đối chiếu thuộc tính ABS nhưng không có fact dương: “Mình chưa tìm thấy thông tin trong dữ liệu hiện có xác nhận mẫu xe nào có ABS. Điều đó không có nghĩa các mẫu đều không có ABS. Bạn quan tâm mẫu nào để mình kiểm lại tài liệu hiện có cho mẫu đó?” Không gắn link của tài liệu phanh/tính năng chung.
- “Evo có ABS không?” cùng trạng thái: “Dữ liệu mình có chưa xác nhận Evo có hay không có ABS.” Không suy từ phanh cơ/đĩa.
- “Tôi là học sinh nên mua xe nào?” khi có vài mẫu được chọn nhưng chưa biết tuổi/ngân sách: nêu ngắn 1–3 lựa chọn kèm đúng fact/nguồn, rồi hỏi tuổi và ngân sách; không khẳng định mẫu nào hợp pháp/phù hợp chỉ từ tốc độ.
- “Giá Evo?” khi có fact đúng điều kiện: trả giá và điều kiện gồm/chưa gồm pin, gắn URL đúng nguồn; không liệt kê các thông số khác.
- “Xin chào” hoặc “cảm ơn”: đáp lại tự nhiên, không gọi source planner và không gắn nguồn giả.

### Cách kiểm và lỗi cần chặn

Tách câu “không thấy chứng cứ” khỏi fact “đã xác minh là không có”. Nếu chỉ mở shortlist, câu trả lời phải nói “trong các nguồn đã tra”, không nói đã kiểm toàn bộ Data v4. Kiểm tên xe, giá, số, đơn vị, điều kiện pin/địa điểm, phủ định, URL và các giới hạn nguồn ở từng claim. Khi AI trả JSON sai hoặc claim bị từ chối, code dùng câu fallback **đúng chủ đề** từ câu hỏi/coverage đã kiểm, không in nguyên tài liệu và không khẳng định nguồn không có. Trường hợp kiến thức chung ngoài Data v4 chỉ dùng khi chính sách đã cho phép, luôn gắn nhãn chưa kiểm chứng và không lưu FAQ.

Ở phần 21, cập nhật `logic.py`, `providers.py`, `natural_writer.py` và một validator hợp đồng đáp án; ở phần 20 xây `coverage` từ retrieval; ở phần 22 thay nhánh `smalltalk` và Jev hỏi lại; ở phần 23 đo số call/token/chi phí. Cập nhật spec/task Jev/FAQ 04 khi thay quy tắc dừng, giữ mask/rule của leader ở ranh giới đã xác định.

## Các phần thực hiện, theo thứ tự

### 19. Chặn mở toàn bộ nguồn tự động

Sửa `source_context.py` để chỉ mở chính xác ID mà planner yêu cầu. Tối đa ba lần gọi planner gồm lần đầu và hai lần mở có mục tiêu; đến giới hạn thì trả kế hoạch không đủ chứng cứ, không tự gửi full corpus. `none|related_only` không tự kích hoạt lượt full. Read ID sai không tạo thêm request full; tool sai để validator xử lý. Lượt sửa ID ở `source_recovery` chỉ nhận evidence đã mở. Trace ghi lý do dừng, số record/index và usage. Đồng bộ prompt `providers.py` về quyền yêu cầu mở rộng. Phạm vi phần này chưa cắt catalog ban đầu hay làm AI trả lời tự nhiên.

Điều kiện kiểm: không có `source_context.stage=full` do fallback tự động; selected ID chưa mở không được dùng làm fact; direct có chứng cứ đã mở giữ nguyên; trace cho biết số lượt và lý do dừng. Đo lại kích thước payload và các câu ABS/học sinh/giá khi được yêu cầu kiểm thử.

### 20. Truy xuất shortlist trước khi gửi AI

Index cục bộ cho catalog và RAG theo xe, field, chủ đề, alias/đồng nghĩa và đoạn nguồn; lấy shortlist có giới hạn trước lượt planner. Giữ câu gốc cho AI, không biến từ khóa thành kết luận. Nếu không xác định được xe/chủ đề, cho AI thấy mục lục ngắn và mở đúng ID nó chọn; không tự gửi toàn bộ catalog. Cấu hình giới hạn record/ký tự; vượt giới hạn phải thu gọn hoặc hỏi rõ, không cắt nửa fact hay điều kiện nguồn.

Điều kiện kiểm: fact đúng xe/đúng điều kiện không mất; câu đồng nghĩa/sai chính tả có đường mở nguồn; preview không thành fact; số input token và tỷ lệ chọn nguồn đúng được đo riêng.

### 21. Hợp đồng đáp án một phần dùng chung

Thay `direct|related_only|none` làm tín hiệu hiển thị bằng `answer_state` gồm `direct`, `partial`, `no_evidence`, `clarify`, `social`; giữ trạng thái nguồn để truy vết. Với mỗi ý: text ngắn + evidence IDs đã mở hoặc câu hỏi bổ sung không cần ID. AI được chọn ý cần nói; code kiểm xe, số, đơn vị, phủ định, điều kiện và nguồn trước khi hiển thị. Claim chưa đủ chứng cứ bị bỏ hoặc chuyển thành hỏi lại. Bỏ ngoại lệ chỉ dành cho học sinh và so sánh xe xăng sau khi ca tương ứng đi qua hợp đồng chung. FAQ chỉ lưu đáp án công khai đã xác minh và replay được.

Điều kiện kiểm: “Xe nào có ABS?” không suy từ phanh cơ/đĩa; “Tôi là học sinh nên mua xe nào?” nêu lựa chọn có nguồn và hỏi tuổi/ngân sách; câu đủ nguồn trả trực tiếp; mỗi claim có đúng link nguồn; không trộn dữ liệu các mẫu.

### 22. Hội thoại tự nhiên và số lần gọi AI

Thay `smalltalk` code/template bằng đáp án AI ngắn cho lời chào có ngữ cảnh. Lời chào lặp lại có thể dùng câu AI đã tạo sẵn/cached; câu hỏi xe và phản hồi riêng của phiên đi AI. Jev dưới ngưỡng được chuyển thành câu hỏi làm rõ có ngữ cảnh theo hợp đồng mới, không dùng intent đoán làm fact. Giữ complaint và ngoài phạm vi ở nhánh an toàn. Với câu fact thông thường, gộp chọn ý và viết đáp án trong một lượt AI khi shortlist đã đủ; code kiểm sau đó. Lượt AI kiểm nghĩa thứ hai chỉ dùng khi code không đủ xác minh hoặc chủ đề có rủi ro cao (an toàn, pháp lý, chính sách, giá nhiều điều kiện). Tool tính số tiếp tục dùng code, không để AI tự tính.

Điều kiện kiểm: lời chào tự nhiên, câu hỏi tiếp giữ context, fact có nguồn, câu thiếu fact nhận câu trả lời hữu ích nhưng không bịa. Mục tiêu thiết kế: một request ViLao cho câu thường chưa cache, hai request khi cần xác minh thêm; không coi đây là số đo hay bảo đảm giá.

### 23. Đo chi phí và luồng thực tế

Gắn `turn_id` cho một câu hỏi từ đầu đến cuối. Trace ghi số call Jev/ViLao, input/output tokens, độ trễ, cache hit, mở rộng nguồn, Writer/verifier/retry và chi phí do provider báo; nếu API không trả tiền, ghép billing export bằng request ID hoặc ghi rõ cost unavailable. Không lưu API key/PII trong log. Trang thử có hai chế độ được gắn nhãn rõ: luồng thường có FAQ và luồng ép Jev bỏ FAQ. Đặt trần call/input token theo lượt và trả trạng thái rõ khi chạm trần.

Điều kiện kiểm: báo cáo trung bình, p95 và tổng chi phí/turn; FAQ hit không gọi AI; số lượt vượt trần; tỷ lệ câu trả đúng có chứng cứ/partial/no-evidence, đối chiếu cùng bộ câu trước và sau. Dự báo 1 triệu lượt theo **chi phí/turn đã đo**, không lấy 10–15 ₫/request làm giá của cả câu.

## Cách thực hiện và trách nhiệm

- Làm một phần mỗi lượt theo `AGENT.md`; sau mỗi phần cập nhật spec/task/description/WORK_STATUS và nêu phần chưa kiểm chứng.
- Owner Jev/FAQ xử lý ranh giới, cache và contract ở spec/task 04. Các sửa retrieval/Writer/tool được ghi rõ để owner tương ứng rà cùng; không tự tuyên bố đã hoàn tất phần mask/rule của leader.
- Giữ Data v4 chỉ đọc, không sửa `.env` hay FAQ thật để làm ví dụ. Không dùng kết quả mock như chứng minh chất lượng live.
