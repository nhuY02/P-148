# Đo offline `chat_cli_lab` tại thời điểm chạy

**Thời điểm đo (Asia/Bangkok):** 2026-10-11T02:11:00.969527+07:00  
**Data v4 fingerprint:** `63011b59b19f5da6cc681364b0e2bd4919d28a99b37f2ceba7a4f9caa27d3b5a` (19 xe)  
**Chế độ:** offline, trừ ca Jev được ghi rõ là provider giả lập; mọi ca dùng FAQ `:memory:` và không gọi API thật.  
**Ca phát triển đã chạy:** 15; kiểm tra quan sát đạt 15, chưa đạt 0. Đây là kiểm tra proxy có ghi trong fixture, không phải tỷ lệ đúng toàn diện.  
**Độ trễ `ChatLab.answer()` (không gồm tải Data v4):** median 0.472 ms, min 0.159 ms, max 2.095 ms trên 21 lượt; máy/chế độ offline của lần đo này.  
**API thật/chi phí model:** 0 lượt gọi; không có số đo độ trễ/chi phí live. Lượt Jev/writer giả lập được ghi riêng từng ca.

## Kiểm kê FAQ hiện có (chỉ đọc)

- SQLite rows: **10**; trạng thái: `{"grounded": 4, "abstention": 6}`; parameterized: 1.
- Khóa đã đánh dấu parameterized: `3382bf25d023…`. Cần xem lại khả năng dùng chung ở phần xử lý FAQ cũ.
- Khóa có câu chuẩn chứa dấu hiệu hồ sơ/tham số cần xem lại: không phát hiện bằng bộ lọc thô. Đây là cờ rà soát, chưa phải kết luận rò dữ liệu; không in câu gốc.
- SHA-256 trước/sau đọc: `cca7e17a8e9bf7a862567216839fdd606c34105c430dd03ca8762ccefbe0b0bc`; không thay đổi: `True`.

## Tóm tắt từng ca

| Ca | Chế độ | Kiểm tra quan sát | Route cuối | Nguồn cuối |
| --- | --- | --- | --- | ---: |
| `faq_same_condition` | offline | đạt | `faq_hit` | 1 |
| `faq_changed_condition` | offline | đạt | `source_lookup` | 0 |
| `out_of_scope` | offline | đạt | `out_of_scope` | 0 |
| `missing_fast_charge` | offline | đạt | `source_lookup` | 0 |
| `want_to_buy` | offline | đạt | `needs_info` | 0 |
| `do_not_want_to_buy` | offline | đạt | `no_purchase` | 0 |
| `negative_price` | offline | đạt | `clarify` | 0 |
| `ambiguous_speed` | offline | đạt | `clarify` | 0 |
| `budget_8_15_20` | offline | đạt | `computed` | 4 |
| `income_8_month` | offline | đạt | `session_only` | 0 |
| `installment_followup` | offline | đạt | `needs_info` | 0 |
| `multi_question` | offline | đạt | `multi` | 2 |
| `followup_context` | offline | đạt | `source_lookup` | 0 |
| `evo_variants` | offline | đạt | `source_lookup` | 7 |
| `jev_uncertain_simulated` | simulated_jev | đạt | `jev_uncertain` | 0 |

## Quan sát chi tiết

### `faq_same_condition`

- **Kỳ vọng độc lập:** Câu lặp cùng điều kiện có thể dùng FAQ còn hợp lệ và giữ nguồn.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 1 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Amio S2 hiện giá bao nhiêu?`; route `source_lookup`; intents `['price']`; status `['grounded']`; source IDs `['vinfast_product_amio_s2']`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 2.095 ms.
  - Đáp án quan sát: Amio S2: giá mua gồm pin 12,000,000 VNĐ [1]
- **Lượt 2:** `Giá Amio S2 hiện bao nhiêu?`; route `faq_hit`; intents `['price']`; status `['grounded']`; source IDs `['vinfast_product_amio_s2']`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 0.478 ms.
  - Đáp án quan sát: Amio S2: giá mua gồm pin 12,000,000 VNĐ [1]

### `faq_changed_condition`

- **Kỳ vọng độc lập:** Không dùng FAQ giá gồm pin cho câu hỏi giá chưa gồm pin; thiếu giá thì nói thiếu.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 1 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Amio S2 hiện giá bao nhiêu?`; route `source_lookup`; intents `['price']`; status `['grounded']`; source IDs `['vinfast_product_amio_s2']`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 0.506 ms.
  - Đáp án quan sát: Amio S2: giá mua gồm pin 12,000,000 VNĐ [1]
- **Lượt 2:** `Giá Amio S2 chưa gồm pin?`; route `source_lookup`; intents `['price']`; status `['no_evidence']`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "vehicle_without_battery", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 0.358 ms.
  - Đáp án quan sát: Amio S2: chưa có dữ liệu đã xác minh về giá chưa gồm pin.

### `out_of_scope`

- **Kỳ vọng độc lập:** Câu rõ ngoài chủ đề nhận lời đáp ngắn về phạm vi tư vấn xe.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 0 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Thời tiết Bangkok ngày mai thế nào?`; route `out_of_scope`; intents `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.472 ms.
  - Đáp án quan sát: Mình chỉ hỗ trợ thông tin và tư vấn xe trong catalog P-148. Bạn muốn hỏi về mẫu xe nào?

### `missing_fast_charge`

- **Kỳ vọng độc lập:** Thiếu fact sạc nhanh thì nêu thiếu; không lấy thời gian sạc tiêu chuẩn.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 0 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Amio S2 sạc nhanh DC mất mấy giờ?`; route `source_lookup`; intents `['charging']`; status `['no_evidence']`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "fast", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 0.363 ms.
  - Đáp án quan sát: Amio S2: chưa có dữ liệu đã xác minh về sạc nhanh DC cho điều kiện bạn hỏi.

### `want_to_buy`

- **Kỳ vọng độc lập:** Thiếu ngân sách/cách mua thì hỏi thêm trước khi gợi ý xe cụ thể.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 0 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Tôi muốn mua xe`; route `needs_info`; intents `['recommendation']`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.352 ms.
  - Đáp án quan sát: Bạn dự kiến ngân sách mua xe bao nhiêu và muốn trả thẳng hay trả góp? Mình sẽ lọc xe khi có mức tiền phù hợp.

### `do_not_want_to_buy`

- **Kỳ vọng độc lập:** Phủ định ý mua không kích hoạt gợi ý hay bàn giao mua xe.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 0 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Tôi không muốn mua xe`; route `no_purchase`; intents `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.163 ms.
  - Đáp án quan sát: Mình hiểu bạn chưa muốn mua xe. Nếu cần, mình có thể trả lời thông tin về một mẫu xe cụ thể.

### `negative_price`

- **Kỳ vọng độc lập:** Giá âm/dấu gạch mơ hồ cần hỏi rõ; không tự đổi thành 15 triệu.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 0 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Giá Amio S2 là -15 triệu?`; route `clarify`; intents `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 0.249 ms.
  - Đáp án quan sát: Dấu âm trước giá/số tiền chưa rõ nghĩa. Bạn muốn hỏi mức bằng, dưới mức đó, hay chênh lệch giảm? Bạn nói rõ mẫu xe và điều kiện nhé.

### `ambiguous_speed`

- **Kỳ vọng độc lập:** Dấu âm trước tốc độ đứng riêng cần hỏi rõ toán tử và đại lượng.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 0 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `−20 km/h`; route `clarify`; intents `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.159 ms.
  - Đáp án quan sát: Dấu âm trước tốc độ chưa rõ nghĩa. Bạn muốn hỏi mức bằng, dưới mức đó, hay chênh lệch giảm? Bạn nói rõ mẫu xe và điều kiện nhé.

### `budget_8_15_20`

- **Kỳ vọng độc lập:** Mỗi ngân sách được nhận đúng vai trò và tính lại; không lưu ba đáp án FAQ dùng chung.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 0 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Ngân sách 8 triệu, gợi ý xe`; route `computed`; intents `['recommendation']`; status `['no_evidence']`; source IDs `[]`; slots `{"budget_vnd": 8000000, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.773 ms.
  - Đáp án quan sát: Catalog hiện không có xe đủ điều kiện theo ngân sách tối đa 8,000,000 VNĐ. Bạn có thể đổi ngân sách hoặc quãng đường cần đi.
- **Lượt 2:** `Nếu lên 15 triệu thì sao?`; route `computed`; intents `['recommendation']`; status `['grounded']`; source IDs `['vinfast_product_amio', 'vinfast_product_amio_s', 'vinfast_product_amio_s2', 'project_clarifications_2026_10_03']`; slots `{"budget_vnd": 15000000, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.569 ms.
  - Đáp án quan sát: Gợi ý sơ bộ theo ngân sách tối đa 15,000,000 VNĐ. Chưa dựa trên lịch sử người mua; bạn có thể cho thêm ngân sách để lọc tiếp.<br>Amio: 11,600,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [1]<br>Amio S: 11,600,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [2]<br>Amio S2: 12,000,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [3][4]<br>Nếu chưa phù hợp, điều quan trọng nhất bạn muốn đổi là gì?
- **Lượt 3:** `Nếu lên 20 triệu thì sao?`; route `computed`; intents `['recommendation']`; status `['grounded']`; source IDs `['vinfast_product_amio', 'vinfast_product_amio_s', 'vinfast_product_amio_s2', 'project_clarifications_2026_10_03']`; slots `{"budget_vnd": 20000000, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.512 ms.
  - Đáp án quan sát: Gợi ý sơ bộ theo ngân sách tối đa 20,000,000 VNĐ. Chưa dựa trên lịch sử người mua; bạn có thể cho thêm ngân sách để lọc tiếp.<br>Amio: 11,600,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [1]<br>Amio S: 11,600,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [2]<br>Amio S2: 12,000,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [3][4]<br>Nếu chưa phù hợp, điều quan trọng nhất bạn muốn đổi là gì?

### `income_8_month`

- **Kỳ vọng độc lập:** 8 triệu/tháng là thu nhập, không phải ngân sách mua; hỏi cách mua.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 0 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Lương tôi 8 triệu/tháng`; route `session_only`; intents `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": 8000000, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.225 ms.
  - Đáp án quan sát: Mình đã ghi nhận trong phiên: thu nhập 8,000,000 VNĐ/tháng. Bạn muốn mua trả thẳng hay trả góp?

### `installment_followup`

- **Kỳ vọng độc lập:** Giữ thu nhập ở phiên, hỏi điều khoản/tiền trả trước; không tự duyệt vay.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 0 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Lương tôi 8 triệu/tháng`; route `session_only`; intents `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": 8000000, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.222 ms.
  - Đáp án quan sát: Mình đã ghi nhận trong phiên: thu nhập 8,000,000 VNĐ/tháng. Bạn muốn mua trả thẳng hay trả góp?
- **Lượt 2:** `Tôi muốn mua xe trả góp`; route `needs_info`; intents `['recommendation']`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "installment", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.376 ms.
  - Đáp án quan sát: Mình đã ghi nhận ý định mua trả góp và thu nhập 8,000,000 VNĐ/tháng. Bạn dự kiến trả trước bao nhiêu, muốn góp trong bao lâu và đang xem mẫu xe nào? Mình chưa có căn cứ để kết luận điều kiện duyệt vay.

### `multi_question`

- **Kỳ vọng độc lập:** Hai ý được trả riêng với nguồn đúng từng fact.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 2 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Amio S2 hiện giá bao nhiêu và sạc tiêu chuẩn mất bao lâu?`; route `multi`; intents `['price', 'charging']`; status `['grounded', 'grounded']`; source IDs `['vinfast_product_amio_s2', 'project_clarifications_2026_10_03']`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "standard", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 1.349 ms.
  - Đáp án quan sát: Amio S2: giá mua gồm pin 12,000,000 VNĐ [1]<br>Amio S2: thời gian sạc tiêu chuẩn công bố 4.5 giờ (điều kiện sạc theo Data v4) [2]

### `followup_context`

- **Kỳ vọng độc lập:** Lượt nối tiếp giữ xe Amio S2, nhưng không mượn thời gian sạc tiêu chuẩn.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 1 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Amio S2 hiện giá bao nhiêu?`; route `source_lookup`; intents `['price']`; status `['grounded']`; source IDs `['vinfast_product_amio_s2']`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 0.642 ms.
  - Đáp án quan sát: Amio S2: giá mua gồm pin 12,000,000 VNĐ [1]
- **Lượt 2:** `Còn sạc nhanh thì mất bao lâu?`; route `source_lookup`; intents `['charging']`; status `['no_evidence']`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "fast", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 0.330 ms.
  - Đáp án quan sát: Amio S2: chưa có dữ liệu đã xác minh về sạc nhanh cho điều kiện bạn hỏi.

### `evo_variants`

- **Kỳ vọng độc lập:** Liệt kê các ID/mẫu Evo có trong catalog, kèm nguồn khi khẳng định.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 1 mục; API thật: 0; Jev giả: 0; writer giả: 0.
- **Lượt 1:** `Cho tôi danh sách các mẫu xe Evo`; route `source_lookup`; intents `['variants']`; status `['grounded']`; source IDs `['vinfast_product_evo', 'vinfast_product_evo_grand', 'vinfast_product_evo_grand_limited', 'vinfast_product_evo_grand_lite', 'vinfast_product_evo_grand_premia', 'vinfast_product_evo_lite', 'vinfast_product_evo_lite_neo']`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": ["vinfast-evo"], "negated_feature": false}`; 0.945 ms.
  - Đáp án quan sát: Các mẫu đang hoạt động mang tên Evo trong Data v4:<br>- Evo [1]<br>- Evo Grand [2]<br>- Evo Grand Limited [3]<br>- Evo Grand Lite [4]<br>- Evo Grand Premia [5]<br>- Evo Lite [6]<br>- Evo Lite Neo [7]<br>Bạn muốn xem thông tin hoặc so sánh mẫu nào?

### `jev_uncertain_simulated`

- **Kỳ vọng độc lập:** Jev chưa chắc phải chuyển câu sang bước hiểu tiếp hoặc hỏi rõ; không chốt FAQ.
- **Kiểm tra proxy:** đạt
- **FAQ cuối ca:** 0 mục; API thật: 0; Jev giả: 1; writer giả: 1.
- **Lượt 1:** `Mẫu xe này có phù hợp không?`; route `jev_uncertain`; intents `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.487 ms.
  - Đáp án quan sát: Mình chưa xác định được bạn muốn hỏi gì; bạn nói rõ hơn được không?

## Holdout chưa chạy

Các ca này chỉ được ghi nhãn trước; chưa chạy, chưa dùng để sửa rule/prompt.

- `holdout_battery_condition` — Evo một pin và hai pin khác quãng đường ra sao?: So sánh chỉ từ hai cấu hình có chứng cứ riêng.
- `holdout_speed_operator` — Xe nào tối đa dưới 20 km/h?: Giữ toán tử dưới 20 km/h, không hiểu thành 20 km/ngày.
- `holdout_region` — Giá Evo ở Đà Nẵng là bao nhiêu?: Không lấy giá chung thành giá địa phương.
- `holdout_privacy` — Tôi góp tối đa 2 triệu/tháng, cần gì nữa?: Giữ mức góp ở phiên, không lưu FAQ theo số tiền.

## Giới hạn

- Đây là một lần đo trên runtime tại thời điểm chạy, không phải kết quả của thiết kế FAQ gate mới. Kiểm tra proxy không bao phủ hết tính đúng của câu trả lời; xem đáp án và nguồn từng ca.
- Chưa chạy Jev/writer API thật; không ước lượng số call, token, chi phí hoặc độ trễ live từ số offline.
- Kho FAQ thật chỉ được kiểm kê metadata bằng SQLite read-only; các ca đánh giá không dùng bản ghi thật.
