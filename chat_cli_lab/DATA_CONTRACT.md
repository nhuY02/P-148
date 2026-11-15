# Hợp đồng dữ liệu FAQ gate (phần 01)

**Trạng thái:** `FAQDecision` được kiểm ở runtime từ phần 04, FAQ hit từ phần 05 và `QueryFrame` từ phần 07. Từ phần 09, lookup/list/compare/explain của đường planner live tạo `EvidenceBundle`; phần 10 nối recommend theo ngân sách tối đa hợp lệ bằng giá mua gồm pin có nguồn. Bundle được kiểm trước khi code render hoặc compose hiện có diễn đạt fact; chính sách trả góp thuộc phần 11. Các JSON bên dưới là fixture minh họa, không phải câu trả lời đã tra Data v4.

## Ranh giới và quyền tạo dữ liệu

1. Code giữ nguyên câu gốc, dấu và đơn vị; tìm danh sách FAQ ứng viên. Jev chỉ trả `FAQDecision`. `selected_key` là đề nghị, không tự cho phép FAQ hit. Code còn phải kiểm mức liên quan, điều kiện, phủ định, hạn dùng, fingerprint và nguồn.
2. Khi FAQ miss, AI đề xuất `QueryFrame` và câu hỏi chuẩn. Code kiểm ID xe với catalog, field/unit với danh sách field được phép, và từng điều kiện với slot **độc lập** đã xác minh từ câu người dùng. Không nhận `fact_id`, `source_id`, giá hay nội dung chứng cứ từ QueryFrame.
3. Executor là nơi duy nhất tạo `EvidenceBundle`. Mỗi fact phải khớp nguyên vẹn một fact trong map đáng tin do executor cung cấp, gồm ID, text, source ID, entity ID và điều kiện. AI writer chỉ nhận bundle sau kiểm tra.
4. Hợp đồng này kiểm cấu trúc và điểm nối tin cậy. Bộ trích slot, quy tắc FAQ hit, executor và kiểm đáp án sẽ được triển khai ở các phần sau. Không coi `canonical_question` AI đề xuất là an toàn để lưu trước khi kiểm công khai/PII và tính tái sử dụng.

## FAQDecision

Đúng bốn khóa: `selected_key` (string thuộc tập ứng viên hoặc `null`), `relevance` (`related`, `unrelated`, `uncertain`), `confidence` (số hữu hạn 0–1), `reason` (chuỗi không rỗng). Runtime dùng confidence của lựa chọn FAQ khi có `selected_key`, còn không có key thì dùng confidence mức liên quan; raw trace giữ cả hai. `reason` runtime là mã chẩn đoán do code tạo, không phải lời giải thích tự do của Jev. Không có trường fact/nguồn. Chọn FAQ đồng thời nói `unrelated` là mâu thuẫn và bị từ chối. `uncertain` không đủ để tạo FAQ hit; phần 05 kiểm điều này.

```json
{"selected_key":"faq-usb-amio","relevance":"related","confidence":0.91,"reason":"jev_choice:related"}
```

Ví dụ trên hợp lệ khi `faq-usb-amio` nằm trong tập ứng viên được truyền vào. Trường hợp sau không hợp lệ vì key không phải ứng viên:

```json
{"selected_key":"faq-tu-dat","relevance":"related","confidence":0.91,"reason":"Tự tạo key"}
```

## QueryFrame

Đúng ba khóa: `operation`, `question_units`, `clarification_question`. `operation` là `lookup`, `list`, `compare`, `recommend`, `explain`, `minimum`, `maximum`, `multi`, `clarify` hoặc `out_of_scope`. `multi` là vỏ cho từ hai ý trở lên; các ý con dùng bảy operation có thể thực thi. `clarify`/`out_of_scope` có danh sách ý rỗng; `clarify` cần một câu hỏi làm rõ, còn các operation khác có `clarification_question: null`.

Mỗi `question_unit` có `operation`, `entity_ids` (ID catalog, không trùng), `field` (tên field được code cho phép hoặc `null`), `conditions`, `negated` (boolean) và `canonical_question` (đề xuất hoặc `null`). `negated` ghi rõ phủ định; nó không được dùng để tự suy ra fact. Câu nhiều ý đặt trong nhiều unit để giữ điều kiện riêng của từng ý.

Điều kiện có đúng `field`, `operator` (`=`, `<`, `<=`, `>`, `>=`), `value`, `unit` và `raw_span` (đoạn nguyên văn nằm trong câu người dùng). Với trường số, `value` là số hữu hạn đúng đơn vị; với trường phân loại `charge_type`/`price_type`, `value` là chuỗi, `operator` chỉ là `=` và `unit` là `null`. `raw_span` giữ dấu. Condition chỉ qua kiểm tra khi trùng một tuple `(field, operator, value, unit, raw_span)` trong tập slot do code xác minh độc lập. Nếu chưa xác minh được toán tử hoặc vai trò tiền, **không** cấp slot; hỏi lại. Không lấy số dương bằng `abs()` từ đầu vào âm.

| Vai trò tiền | `field` | `unit` | Ý nghĩa |
| --- | --- | --- | --- |
| Ngân sách mua | `purchase_budget` | `vnd` | Mức tiền mua xe, không suy từ lương. |
| Thu nhập tháng | `monthly_income` | `vnd_per_month` | Dữ liệu phiên; không tự biến thành ngân sách hay phê duyệt vay. |
| Tiền trả trước | `down_payment` | `vnd` | Tham số trả góp. |
| Giới hạn góp tháng | `monthly_payment_limit` | `vnd_per_month` | Tham số trả góp, khác thu nhập. |

Tiền phải là số nguyên VND dương. Đại lượng vật lý không âm. `field_units` do code cấp chỉ định đơn vị từng trường; ví dụ `max_speed_kmh → km/h`, `daily_distance_km → km/day`. Vì vậy 20 km/h không thể bị kiểm như 20 km/ngày. Câu chứa số có dấu âm như `-20km/h` hoặc `−20 km/h` phải vào `clarify`, kể cả khi AI đề xuất điều kiện tốc độ dương.

Ví dụ hợp lệ khi catalog có `vinfast-amio-s2`, `field_units` có `purchase_budget: vnd`, và code đã xác minh tuple tương ứng:

```json
{"operation":"recommend","question_units":[{"operation":"recommend","entity_ids":["vinfast-amio-s2"],"field":null,"conditions":[{"field":"purchase_budget","operator":"<=","value":15000000,"unit":"vnd","raw_span":"ngân sách 15 triệu"}],"negated":false,"canonical_question":null}],"clarification_question":null}
```

Với câu `-20km/h`, JSON hợp lệ là:

```json
{"operation":"clarify","question_units":[],"clarification_question":"Bạn muốn nói tốc độ tối đa dưới 20 km/h hay điều gì khác?"}
```

JSON sau **không hợp lệ** cho câu `lương 8 triệu/tháng`: vai trò tiền và đơn vị sai, và code không được cấp slot `purchase_budget` từ câu này.

```json
{"operation":"recommend","question_units":[{"operation":"recommend","entity_ids":[],"field":null,"conditions":[{"field":"purchase_budget","operator":"<=","value":8000000,"unit":"vnd_per_month","raw_span":"lương 8 triệu/tháng"}],"negated":false,"canonical_question":null}],"clarification_question":null}
```

`clarification_question` cùng câu gốc và các dữ kiện đã xác nhận nằm trong **phiên chat**, không thành FAQ. Câu hỏi/đáp án theo ngân sách, lương, tiền trả trước, quãng đường hoặc trả góp được tính lại theo lượt; chỉ Q&A công khai, tĩnh, có nguồn và đã kiểm mới đủ điều kiện xét lưu FAQ.

Một QueryFrame hợp lệ về cấu trúc chưa cho phép đưa ra gợi ý xe. Ví dụ frame mang duy nhất `monthly_income` vẫn thiếu ngân sách/cách mua; executor phải trả `needs_info` hoặc hỏi lại, không coi thu nhập là `purchase_budget`. Từ phần 08, runtime giữ pending trong RAM với `raw_message`, `confirmed_conditions`, `clarification_question`, `missing`, `created_at`, `attempts`. `raw_message` có thể chứa thông tin riêng nên không được ghi vào FAQ SQLite hay `faq_view.md`; sau câu trả lời làm rõ, code xác minh lại slot và lập QueryFrame tiếp. Reset/hủy xóa pending; TTL 600 giây hoặc hai đáp án không phù hợp liên tiếp làm pending hết hiệu lực. Câu hỏi mới rõ được xử lý riêng; lượt ghép pending không ghi hoặc thay FAQ.

## EvidenceBundle

Đúng ba khóa: `status` (`grounded`, `partial`, `no_evidence`, `needs_info`), `facts` và `missing`. `grounded` cần fact, không có thiếu hụt; `partial` cần cả fact và lý do thiếu; `no_evidence`/`needs_info` không có fact và cần lý do. Mỗi fact có `fact_id`, `text`, `source_id`, `entity_id` (ID xe hoặc `null` cho chính sách chung), `conditions` (điều kiện giá, pin, vùng, thời gian, phương pháp sạc...). Mỗi điều kiện chứng cứ là `{field, operator, value, unit}`; `value` có thể là chuỗi, số hoặc boolean, `unit` là chuỗi hoặc `null`. Điều kiện có kiểu giúp code so khớp cùng cấu hình trước khi dùng lại FAQ; không dùng chuỗi mô tả tự do để quyết định tương đương. Toàn bộ đối tượng fact phải khớp bản executor đưa vào `trusted_facts`; không tin ID hoặc nguồn do AI tự đặt. `missing` là danh sách chuỗi giải thích thiếu chứng cứ/thông tin, không phải fact.

Fixture hợp lệ nếu executor cấp đúng map `{"fixture-price-1": <fact bên dưới>}`:

```json
{"status":"grounded","facts":[{"fact_id":"fixture-price-1","text":"Giá minh họa trong fixture","source_id":"fixture-source-1","entity_id":"vinfast-amio-s2","conditions":[{"field":"price_type","operator":"=","value":"purchase_with_battery","unit":null},{"field":"location","operator":"=","value":"national","unit":null}]}],"missing":[]}
```

Đổi `source_id` trong JSON trên thành `nguon-AI-tu-dat` là không hợp lệ, kể cả khi `fact_id` vẫn tồn tại: nội dung không còn khớp fact do executor cấp. Đây là kiểm tra quyền sở hữu dữ liệu; kiểm độ mạnh chứng cứ và chọn đúng fact theo câu hỏi thuộc phần 09.

## Chính sách trả góp (phần 11)

`term_months` là số nguyên tháng dương trong hồ sơ RAM, tách khỏi tiền. `purchase_method` giữ cách mua; đổi sang trả thẳng bỏ pending trả góp, reset xóa cách mua/hồ sơ. Lời bổ sung số tiền chỉ được gán vai trò theo trường đang hỏi, rồi parse/kiểm lại.

Guard tài chính trực tiếp gọi code `installment.advise`, bỏ qua FAQ/writer/provider. Không ghi kết quả riêng hoặc thu nhập vào FAQ. Thu nhập không tham gia công thức, không suy duyệt vay hay tỷ lệ lương cố định.

Schema điều khoản dự kiến chỉ nhận `policy_type=installment_loan`, phạm vi xe rõ, giá gồm pin, vùng phù hợp, ngày bắt đầu/kết thúc còn hiệu lực. Các trường typed có provenance/source registry: `formula`, `annual_rate_percent`, `fees_vnd`, `fees_complete`, `term_months`, `minimum_down_payment_vnd`. Đây là contract code/fixture, chưa phải schema có dữ liệu production trong Data v4. Ưu đãi hỗ trợ lãi không thay hợp đồng vay.

Chỉ công thức `zero_interest_equal_principal`, lãi 0, phí 0 và xác nhận phí đầy đủ được hỗ trợ: gốc = giá có nguồn − trả trước; chia số nguyên VNĐ theo kỳ, phân dư 1 VNĐ vào các kỳ đầu, tổng đúng gốc. Nhiều hợp đồng cùng áp dụng hoặc công thức khác đều không tính. Data v4 hiện thiếu hợp đồng nên báo thiếu và hỏi bổ sung. Fixture `SYNTHETIC TEST ONLY` chỉ trong RAM, không thêm vào Data v4.

## Grounded writer proposal (phần 12)

`compose_grounded(request)` nhận QueryFrame rút gọn (`operation`, `question_units` có operation/entity_ids/field/negated/conditions không raw_span), EvidenceBundle giữ status/facts/missing và code answer_parts `{id,text}`. Không gửi raw message, history, session, draft canonical hoặc toàn source documents. Conditions typed vẫn giữ số/đơn vị cần cho câu trả lời.

Provider trả `{proposal:{canonical_question: string|null, answer_parts:[{id,text}]},usage}`. Canonical là đề xuất chưa kiểm privacy/semantic; không dùng làm key FAQ. Parser chỉ kiểm shape/kiểu/độ dài (response tối đa 32000 ký tự), không chứng nhận fact/source/điều kiện. Prompt yêu cầu giữ mọi fact/điều kiện, no_evidence/needs_info chỉ missing/hỏi thêm, partial giữ cả thiếu hụt. Code tự gắn citation.

Runtime QueryFrame ghi `writer.called`, `writer.proposal`, `usage`, `acceptance=pending_part_13`, `fallback=code_evidence`; `applied=false` trong phần 12. Lỗi provider/shape có error và code fallback. Không hiển thị/lưu FAQ proposal chưa kiểm. API/fixture chỉ có compose legacy không được thay cho compose_grounded trên đường QueryFrame; legacy interpret/compose giữ hành vi trước đó. Phần 13 sẽ kiểm từng phần và canonical trước khi chấp nhận.

## Kiểm lời đáp (phần 13, thay trạng thái pending phần12)

Grounded request thêm `canonical_reference` do code cấp. Provider phải dùng nguyên reference hoặc null; reference hiện chỉ cho lookup giá mua gồm pin/tốc độ một xe, grounded, không condition/phủ định/PII. Ngoài mẫu phải null. Canonical khác reference bị từ chối, không được dùng làm FAQ.

`validate_grounded` kiểm shape, số lượng, ID và thứ tự phần đáp án; nội dung phải giữ nguyên theo thứ tự (chỉ khác case/whitespace hoặc thêm lời dẫn `Theo dữ liệu: ` / `Theo dữ liệu đã xác minh: `). Quy tắc này chặn đổi quan hệ, dấu, số, xe, đơn vị, điều kiện hoặc phủ định mà so tập từ không chứng minh được. Không phải bộ hiểu semantic cho paraphrase tự do; câu hợp nghĩa nhưng ngoài quy tắc vẫn fallback. Legacy validate_parts được siết cùng quy tắc.

Item có nguồn phải khớp text/source_id của fact executor trong bundle; source phải tồn tại registry và metadata đúng data.cite. Model không được cấp trường source/citation. Citation lấy nguyên từ item code, không lấy từ model. Giữ cả thiếu hụt của partial/no_evidence/needs_info; bỏ phần thiếu hoặc bịa fact đều fail.

Pass toàn bộ mới `writer.applied=true`, `acceptance=validated`, ghi canonical đã kiểm. Fail toàn bộ giữ code fallback, `applied=false`, `acceptance=rejected`, error/reason/fallback; không apply từng phần trước khi kiểm hết. Không ghi proposal vào FAQ trong phần13. Test14 lượt sau sẽ quyết định lưu FAQ hợp lệ.

## FAQ mới schema2 (phần14)

Chỉ đường QueryFrame + writer.applied/acceptance=validated + canonical public đã kiểm mới được ghi FAQ mới. Một unit lookup không condition, bundle grounded, mọi item có nguồn, không profile/PII/ngân sách/thu nhập/trả trước/mức góp/quãng đường/tuổi/kỳ hạn/pending. Không lưu raw message hoặc raw spans; unit canonical draft xóa về null. Mẫu canonical hiện hỗ trợ giá gồm pin/tốc độ/USB một xe; trường hợp khác không lưu.

`validation_version=2` trong bảng hiện có, metadata schema_version2 gồm public query_frame, bundles, slot_signature, semantic_key/numeric cũ và payload_hash. Key SHA256 từ schema2/frame/bundle/answer_parts có nguồn/fingerprint Data v4. Trước save, replay executor, kiểm lời đã duyệt và source mapping/metadata; không chỉ tin cờ applied.

Hit2 cần Jev chọn đúng candidate và qua gates nguồn/TTL/grounded/hash; điều kiện/slot phải khớp, executor replay bundle hiện tại phải giống, public key và canonical/lời đáp phải qua validator13. Nguồn mất/metadata đổi hoặc fact hết hiệu lực/đổi đều miss kể cả fingerprint trong fixture chưa đổi. TTL30 ngày kể từ save/touch; expiry bằng thời điểm kiểm thì hết hạn. View được cập nhật từ SQLite sau save/touch/prune.

Legacy/offline trả lời vẫn hoạt động nhưng không tạo FAQ schema1 mới; không audit/migrate các hàng cũ trong phần14. Test fixtures cũ phải nâng expectation khi chạy test chung. FAQ thật chưa bị sửa trong lượt triển khai này.

## FAQ legacy (phần15, siết quyền hit)

Chỉ validation_version2 vào candidate và gate hit; version0/1/unknown luôn bị chặn, kể cả có nguồn hoặc hash payload schema1. Legacy bridge `_one` không dùng cache riêng để bỏ qua gate. Mở DB cũ thêm cột thiếu mặc định0/{} là mở rộng schema, không xác minh/migrate nội dung; giữ nguyên key/question/answer/sources/count/date/expiry. Không auto prune khi mở/save; TTL vẫn loại khỏi candidate/get và explicit prune vẫn xóa.

`legacy_faq.audit_database` kết nối SQLite read-only/query_only, đóng connection bằng closing, hash DB trước/sau. Report không có raw câu/đáp án/PII hay key legacy thô, chỉ row_ref SHA256 rút gọn/version/classification/reasons. Legacy luôn blocked_legacy và nêu cần frame/answer reverify. Không suy chứng cứ từ metadata thiếu.

Audit schema2 dùng public slot_signature đã lưu để kiểm scope của bản ghi (canonical có thể khác cờ parser câu gốc), vẫn replay/check hash/key/canonical/source. eligible_after_runtime_gate chỉ nghĩa bản ghi vượt kiểm code trong scope lưu; không thay Jev/current-query gate runtime. View mới ghi legacy không được hit, schema2 còn cần kiểm TTL/điều kiện/chứng cứ. View lịch sử trên đĩa không xác nhận quyền hit.

Không chuyển các hàng legacy thành trusted bằng ALTER/UPDATE. Tái xác minh câu công khai qua pipeline14 tạo row2 mới; bản gốc giữ để kiểm toán cho tới explicit prune theo TTL. DB thật10 hàng được kiểm chỉ đọc, không migrate trong lượt15.

## Sửa theo đánh giá16

VND nguyên/thousands có đơn vị đồng/VND được nhận và giữ vai trò tiền; fuzzy không đổi đồng thành đường. Tốc độ/vận tốc cực đại là synonym chung của thuộc tính tốc độ tối đa.

Candidate Jev thêm code_equivalent, chỉ true sau toàn bộ code gate schema2 với câu hiện tại. Đây là tín hiệu, không auto-hit. Provider chỉ cho chọn với ngưỡng verified0.7 khi candidate true; trường hợp khác ngưỡng gốc0.8. Gate hit cuối vẫn kiểm schema2/condition/hash/source/replay, và confidence tối thiểu verified; legacy luôn chặn. Test xác nhận Jev chọn none dù code_equivalent true không hit. Thay đổi sau baseline thực confidence0.72, không coi mẫu nhỏ là calibration.

Số đo live/controlled/offline không gộp như cùng mode. API thất bại sandbox chỉ là attempts, không successes. Tập tựsoạn16 đã dùng tìm lỗi nên sau sửa là regression, không chứng minh holdout độc lập. Chưa đạt fullsuite, không chuyển runtime17.

## Nhánh xã giao/hồ sơ phiên trên đường planner (sửa CLI phần16)

Câu chào thuần hoặc lời khai nghề/học sinh/sinh viên đầy đủ được typed session guard xử lý sau Jev, routing.branch=session và reason verified_greeting_only/verified_profile_only. Các lượt này không thuộc operation QueryFramecatalog, không cầnplanner/writer/fact/source/FAQ. Hồ sơ vẫn chỉRAM; câu hỏi mở sau profile không khóa pending. Fullmatch không bắt câu ghép; “chào,giáAmio?” hoặc “tôilàshipper,gợiýxe” vẫn xử lýplanner và gatebằng chứng bình thường. Chỉ in header lựa chọn khi có factrecommendation; không biến missingbudget thành lựa chọn xe.


## Xuất JSON và ngữ cảnh phiên (2026-10-11)

Runtime vẫn dùng RAM cho profile/pending/last_outcome. Theo yêu cầu người dùng, CLI xuất bản local chứa thông tin phiên trong state/sessions/session_<id>.json: latest_state và history với snapshot mỗi lượt, reset/error, câu nhập, QueryFrame/EvidenceBundle, thay đổi thông số và kết quả. Không nạp các file này vào runtime hoặc FAQ; reset xóa RAM nhưng giữ bản xuất. Mỗi run dùng session_id riêng. FAQ JSON xuất từ SQLite sau commit, giữ schema/source/conditions/expiry; file xuất không chứng minh quyền hit và không thể thay dữ liệu bằng chỉnh JSON. Không ghi API key/raw provider response.

Câu tiền nối tiếp ngắn được bổ sung vai trò khi recommend đang hoạt động và budget đã xác nhận; giữ original/effective_message trong trace. Pending budget_role giữ amount chờ riêng; xác nhận vai trò không tạo amount mới. Last_outcome cấp cho planner; next_steps code tra giá có nguồn trong phạm vi model/battery/location đã xác nhận, không tự tăng ngân sách. Ca mới được kiểm provider giả lập; chưa kiểm API live mới.

## AI đánh giá ý nghĩa chứng cứ và chọn phần liên quan (2026-10-11)

Grounded writer vẫn chỉ viết từ bundle/parts và không tự thêm fact. Bước riêng assess_evidence nhận câu gốc, previous_turn, profile đã xác nhận, QueryFrame/bundles và tối đa12 ứng viên RAG có nguồn/scope/capability/thời hạn. Output chỉ units(status,related_ids): direct,related_only,none,needs_info. Mỗi related_only chọn tối đa3ID cấp sẵn; code không chấp nhận text/source/ID mới, nâng missing/partial lên direct hoặc sai số units.

Code giữ toàn đoạn nguồn và gắn nguồn đã có. Related-only ghi rõ chỉ là thông tin liên quan, không phải kết luận; không gọi grounded writer hay lưu FAQ như đáp án trực tiếp. Review lỗi không đưa danh sách chưa kiểm và không tuyên bố dữ liệu hoàn toàn không có đáp án. Trace/JSON giữ evidence_review, câu trước và answer_statuses. Sau sửa17, `units.status` giữ mức chứng cứ trực tiếp (`no_evidence` khi review none/related_only), `units.relevance` giữ lựa chọn review; route vẫn có thể related_only. Câu trả lời giữ câu hỏi con đang thiếu và missing details. AI được hướng dẫn chọn đoạn giải thích điều kiện, tránh đoạn chứa số của điều kiện khác; code không cắt đoạn nguồn. Live5baseline công khai sau sửa đạt5/5checks, không chứng minh độ đúng model trên mọi câu. Provider cũ thiếu giao diện chỉ dùng trong compatibility tests. Data v4 không sửa; không tạo chứng cứ chống cháy từ BMS/LFP/tên xe. Retrieval vẫn từ khóa và có giới hạn, chưa đảm bảo tìm mọi đoạn.


## Cập nhật phản hồi và vòng đời FAQ (2026-10-11)

Chính sách hiện hành theo xác nhận mới của người dùng: đáp án công khai đủ chứng cứ được giữ làm ứng viên; lưu khi người dùng chấp nhận rõ, chuyển sang câu hỏi mới hoặc thoát phiên. Không phản hồi được ghi là topic_change/session_close, không được ghi thành hài lòng. Revalidate nguồn và evidence trước mỗi commit.

- AI đọc phản hồi tự nhiên trong ngữ cảnh. `other` tiếp tục planner để xử lý tin nhắn; không có câu mẫu hỏi xác nhận/chỉ chỗ cần sửa. Planner/evidence review nhận được câu hỏi mới cũng giải quyết nhãn feedback chưa rõ.
- Khi bị chê, FAQ đang dùng thành disputed, ngừng hit; AI nhận câu gốc + phản hồi để phân tích lại. Bản mới phải qua gate nguồn/writer; lưu và thay câu hỏi/đáp án cũ cùng transaction. Không đủ nguồn thì chưa thay, FAQ cũ vẫn ngừng dùng.
- Production chuyển planner lỗi/unsupported, pending mơ hồ, số âm, needs_info và thiếu chứng cứ trả góp qua AI. Lượt session thuần mà Jev chưa chắc có AI session assessment. Offline/compatibility vẫn giữ guard tách biệt.
- `/quit`, EOF/Ctrl+C hoặc kết thúc CLI một lượt ghi close. `/reset` bỏ ứng viên. Tắt cưỡng bức chưa bảo đảm commit RAM. FAQ JSON và JSON phiên ghi feedback/revision/close; `--json` một lượt vẫn một JSON object.
- Kiểm mới:24/24 test riêng,283/283 tests và62/62 acceptance đạt. Providers giả lập, chưa gọi live mới; số live và nhóm file cũ ở dưới là lịch sử. Schema/shortlist lexical12/validator nội dung nguồn vẫn là giới hạn hiện hành. Chưa thực hiện17.

Log đầy đủ: [16_feedback_faq.md](description/16_feedback_faq.md). Thoát CLI cũ và chạy lại `./run.ps1 -Mode live --trace`.



## Trình bày danh mục (sửa sau17)

### Bổ sung phép cực trị giá

QueryFrame thêm operation minimum/maximum (cả envelope và question_units), field bắt buộc price_vnd. Hình dạng6khóa unit không đổi. Planner phải giữ yêu cầu rẻ nhất/giá thấp nhất hoặc đắt nhất/giá cao nhất, đúng chiều và xe được nêu; không biến thành list không lọc. Chưa hỗ trợ cực trị các field khác hoặc phủ định cực trị. Executor chỉ xét active catalog và giá dương/hữu hạn có nguồn đúng điều kiện; không trộn giá vùng khác nếu chưa chỉ định vùng. Giá mặc định gồm pin; cùng giá giữ mọi xe thắng. Fact conditions thêm selection và verified_price_models để AI review hiểu phép chọn do code tính. Header giới hạn phạm vi dữ liệu, không claim toàn thị trường; FAQ canonical/admission không mở cho phép này. Kiểm controlled10/10, chưa đo API live ca mới.

`catalog_presentation` chỉ chạy sau writer validation với một unit list không field/filter/phủ định, bundle grounded và toàn facts field=catalog. Không đổi bundle, admission FAQ hoặc writer validator. Danh sách hơn5mẫu mặc định preview5entity khác nhau, ưu tiên prefix tên khác nhau; không suy taxonomy, giá hoặc mức phù hợp. Yêu cầu đầy đủ trả full, phủ định “không cần đầy đủ” không kích hoạt full. Danh sách ngắn/filtered/multi/lookup giữ nguyên.

Result `presentation` gồm mode/catalog_preview hoặc catalog_full, total_models, shown_entity_ids, full_answer/full_citations; JSON phiên giữ trường này và full bundle. citations ngoài cùng chỉ của mẫu hiển thị, giữ đánh số đúng cho answer preview. Trace preview chỉ in writer proposal_summary(canonical_question,answer_part_count), không sửa result JSON. Nhận dạng yêu cầu đầy đủ hữu hạn, kiểm bằng providers controlled, chưa đo API live cho câu catalog mới. Không triển khai FAQ xã giao trong sửa này.

## Protocol18 — derived tool evidence

DataSource fingerprint gồm thêm structured/energy_profiles.json. ToolRequest schema1 dùng request_id như question-unit link, tool_name allowlist, arguments field→typed input refID, unresolved_mentions. Planner envelope {frame,tool_requests} cho tối đa4units; frame catalog có thể null. ToolResult18.1 giữ inputs_used/input_provenance (user/session/catalog/derived energy profile), catalog_facts, outputs, source_refs, assumptions/warnings/missing, status, calculation_scope và data_fingerprint. Derived result không thay nguồn gốc, missing không0. SessionJSON xuất tool_requests/tool_results/input_changes; latest_state giữ tool_inputs. Tool scenario không vào FAQ; nguồn/profile thay đổi invalidates fingerprint cũ. Grammar đầu vào hữu hạn xem log18; chưa có bộ giá mặc định xác minh cho adapter lab.
