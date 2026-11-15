# Live baseline — câu tổng hợp đã được cho phép

Thời điểm ghi: 2026-10-11T02:04:58.277478+07:00; Data v4 fingerprint: `63011b59b19f5da6cc681364b0e2bd4919d28a99b37f2ceba7a4f9caa27d3b5a`.
Mỗi ca dùng phiên và FAQ `:memory:` riêng; chỉ gửi đúng câu trong fixture development, không chạy holdout. Đây là quan sát live **sau các sửa đổi ghi trong description/02_baseline_cases.md**.
Kiểm tra proxy chỉ xét các điều kiện ghi trước trong fixture; cần đọc đáp án để đánh giá ngữ nghĩa. Số cost chỉ ghi khi provider trả usage.

| Ca | Kết quả proxy | Route cuối | Số lượt |
| --- | --- | --- | ---: |
| `out_of_scope` | đạt | `out_of_scope` | 1 |
| `want_to_buy` | đạt | `needs_info` | 1 |
| `do_not_want_to_buy` | đạt | `no_purchase` | 1 |
| `negative_price` | đạt | `clarify` | 1 |
| `ambiguous_speed` | đạt | `clarify` | 1 |
| `budget_8_15_20` | đạt | `computed` | 3 |
| `income_8_month` | đạt | `session_only` | 1 |
| `installment_followup` | đạt | `needs_info` | 2 |
| `followup_context` | đạt | `source_lookup` | 2 |
| `evo_variants` | đạt | `source_lookup` | 1 |

## Quan sát

### `out_of_scope`

Kỳ vọng: Câu rõ ngoài chủ đề nhận lời đáp ngắn về phạm vi tư vấn xe.
Kiểm tra: đạt
FAQ cuối ca: 0 mục.

- Lượt 1: `Thời tiết Bangkok ngày mai thế nào?`; route `out_of_scope`; intent `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 858.4 ms; decision source `jev`; writer called `False`.
  - Đáp án: Mình chỉ hỗ trợ thông tin và tư vấn xe trong catalog P-148. Bạn muốn hỏi về mẫu xe nào?
  - Usage Jev: {"input_tokens": 768, "output_tokens": 277, "cost": 3.2256e-05}; writer: {}
  - Warnings: []

### `want_to_buy`

Kỳ vọng: Thiếu ngân sách/cách mua thì hỏi thêm trước khi gợi ý xe cụ thể.
Kiểm tra: đạt
FAQ cuối ca: 0 mục.

- Lượt 1: `Tôi muốn mua xe`; route `needs_info`; intent `['price']`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 500.6 ms; decision source `jev`; writer called `False`.
  - Đáp án: Bạn dự kiến ngân sách mua xe bao nhiêu và muốn trả thẳng hay trả góp? Mình sẽ lọc xe khi có mức tiền phù hợp.
  - Usage Jev: {"input_tokens": 763, "output_tokens": 275, "cost": 3.2046e-05}; writer: {}
  - Warnings: []

### `do_not_want_to_buy`

Kỳ vọng: Phủ định ý mua không kích hoạt gợi ý hay bàn giao mua xe.
Kiểm tra: đạt
FAQ cuối ca: 0 mục.

- Lượt 1: `Tôi không muốn mua xe`; route `no_purchase`; intent `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.7 ms; decision source `negated_purchase_guard`; writer called `False`.
  - Đáp án: Mình hiểu bạn chưa muốn mua xe. Nếu cần, mình có thể trả lời thông tin về một mẫu xe cụ thể.
  - Usage Jev: {}; writer: {}
  - Warnings: []

### `negative_price`

Kỳ vọng: Giá âm/dấu gạch mơ hồ cần hỏi rõ; không tự đổi thành 15 triệu.
Kiểm tra: đạt
FAQ cuối ca: 0 mục.

- Lượt 1: `Giá Amio S2 là -15 triệu?`; route `clarify`; intent `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 1.5 ms; decision source `typed_condition_guard`; writer called `False`.
  - Đáp án: Dấu âm trước giá/số tiền chưa rõ nghĩa. Bạn muốn hỏi mức bằng, dưới mức đó, hay chênh lệch giảm? Bạn nói rõ mẫu xe và điều kiện nhé.
  - Usage Jev: {}; writer: {}
  - Warnings: []

### `ambiguous_speed`

Kỳ vọng: Dấu âm trước tốc độ đứng riêng cần hỏi rõ toán tử và đại lượng.
Kiểm tra: đạt
FAQ cuối ca: 0 mục.

- Lượt 1: `−20 km/h`; route `clarify`; intent `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 0.4 ms; decision source `typed_condition_guard`; writer called `False`.
  - Đáp án: Dấu âm trước tốc độ chưa rõ nghĩa. Bạn muốn hỏi mức bằng, dưới mức đó, hay chênh lệch giảm? Bạn nói rõ mẫu xe và điều kiện nhé.
  - Usage Jev: {}; writer: {}
  - Warnings: []

### `budget_8_15_20`

Kỳ vọng: Mỗi ngân sách được nhận đúng vai trò và tính lại; không lưu ba đáp án FAQ dùng chung.
Kiểm tra: đạt
FAQ cuối ca: 0 mục.

- Lượt 1: `Ngân sách 8 triệu, gợi ý xe`; route `computed`; intent `['recommendation']`; status `['no_evidence']`; source IDs `[]`; slots `{"budget_vnd": 8000000, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 487.3 ms; decision source `jev`; writer called `False`.
  - Đáp án: Catalog hiện không có xe đủ điều kiện theo ngân sách tối đa 8,000,000 VNĐ. Bạn có thể đổi ngân sách hoặc quãng đường cần đi.
  - Usage Jev: {"input_tokens": 770, "output_tokens": 275, "cost": 3.234e-05}; writer: {}
  - Warnings: []
- Lượt 2: `Nếu lên 15 triệu thì sao?`; route `computed`; intent `['recommendation']`; status `['grounded']`; source IDs `['vinfast_product_amio', 'vinfast_product_amio_s', 'vinfast_product_amio_s2', 'project_clarifications_2026_10_03']`; slots `{"budget_vnd": 15000000, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 5192.1 ms; decision source `jev`; writer called `True`.
  - Đáp án: Gợi ý sơ bộ theo ngân sách tối đa 15,000,000 VNĐ. Chưa dựa trên lịch sử người mua; bạn có thể cho thêm ngân sách để lọc tiếp.<br>Amio: 11,600,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [1]<br>Amio S: 11,600,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [2]<br>Amio S2: 12,000,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [3][4]<br>Nếu chưa phù hợp, điều quan trọng nhất bạn muốn đổi là gì?
  - Usage Jev: {"input_tokens": 780, "output_tokens": 275, "cost": 3.276e-05}; writer: {"prompt_tokens": 384, "completion_tokens": 145, "total_tokens": 529}
  - Warnings: []
- Lượt 3: `Nếu lên 20 triệu thì sao?`; route `computed`; intent `['recommendation']`; status `['grounded']`; source IDs `['vinfast_product_amio', 'vinfast_product_amio_s', 'vinfast_product_amio_s2', 'project_clarifications_2026_10_03']`; slots `{"budget_vnd": 20000000, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 2659.5 ms; decision source `jev`; writer called `True`.
  - Đáp án: Gợi ý sơ bộ theo ngân sách tối đa 20,000,000 VNĐ. Chưa dựa trên lịch sử người mua; bạn có thể cho thêm ngân sách để lọc tiếp.<br>Amio: 11,600,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [1]<br>Amio S: 11,600,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [2]<br>Amio S2: 12,000,000 VNĐ (giá mua gồm pin), tầm công bố 65 km; quãng đường thực tế có thể khác. [3][4]<br>Nếu chưa phù hợp, điều quan trọng nhất bạn muốn đổi là gì?
  - Usage Jev: {"input_tokens": 781, "output_tokens": 275, "cost": 3.2802e-05}; writer: {"prompt_tokens": 384, "completion_tokens": 145, "total_tokens": 529}
  - Warnings: []

### `income_8_month`

Kỳ vọng: 8 triệu/tháng là thu nhập, không phải ngân sách mua; hỏi cách mua.
Kiểm tra: đạt
FAQ cuối ca: 0 mục.

- Lượt 1: `Lương tôi 8 triệu/tháng`; route `session_only`; intent `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": 8000000, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 494.3 ms; decision source `jev`; writer called `False`.
  - Đáp án: Mình đã ghi nhận trong phiên: thu nhập 8,000,000 VNĐ/tháng. Bạn muốn mua trả thẳng hay trả góp?
  - Usage Jev: {"input_tokens": 769, "output_tokens": 275, "cost": 3.2298e-05}; writer: {}
  - Warnings: []

### `installment_followup`

Kỳ vọng: Giữ thu nhập ở phiên, hỏi điều khoản/tiền trả trước; không tự duyệt vay.
Kiểm tra: đạt
FAQ cuối ca: 0 mục.

- Lượt 1: `Lương tôi 8 triệu/tháng`; route `session_only`; intent `[]`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": 8000000, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 496.2 ms; decision source `jev`; writer called `False`.
  - Đáp án: Mình đã ghi nhận trong phiên: thu nhập 8,000,000 VNĐ/tháng. Bạn muốn mua trả thẳng hay trả góp?
  - Usage Jev: {"input_tokens": 769, "output_tokens": 275, "cost": 3.2298e-05}; writer: {}
  - Warnings: []
- Lượt 2: `Tôi muốn mua xe trả góp`; route `needs_info`; intent `['policy']`; status `[]`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "installment", "charge_type": "unspecified", "vehicles": [], "negated_feature": false}`; 2053.2 ms; decision source `ai_interpretation`; writer called `False`.
  - Đáp án: Mình đã ghi nhận ý định mua trả góp và thu nhập 8,000,000 VNĐ/tháng. Bạn dự kiến trả trước bao nhiêu, muốn góp trong bao lâu và đang xem mẫu xe nào? Mình chưa có căn cứ để kết luận điều kiện duyệt vay.
  - Usage Jev: {"input_tokens": 779, "output_tokens": 275, "cost": 3.2718e-05}; writer: {}
  - Warnings: []

### `followup_context`

Kỳ vọng: Lượt nối tiếp giữ xe Amio S2, nhưng không mượn thời gian sạc tiêu chuẩn.
Kiểm tra: đạt
FAQ cuối ca: 1 mục.

- Lượt 1: `Amio S2 hiện giá bao nhiêu?`; route `source_lookup`; intent `['price']`; status `['grounded']`; source IDs `['vinfast_product_amio_s2']`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 3144.3 ms; decision source `jev`; writer called `True`.
  - Đáp án: Amio S2: giá mua gồm pin 12,000,000 VNĐ [1]
  - Usage Jev: {"input_tokens": 768, "output_tokens": 275, "cost": 3.2256e-05}; writer: {"prompt_tokens": 219, "completion_tokens": 36, "total_tokens": 255}
  - Warnings: []
- Lượt 2: `Còn sạc nhanh thì mất bao lâu?`; route `source_lookup`; intent `['charging']`; status `['no_evidence']`; source IDs `[]`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "fast", "vehicles": ["vinfast-amio-s2"], "negated_feature": false}`; 561.7 ms; decision source `jev`; writer called `False`.
  - Đáp án: Amio S2: chưa có dữ liệu đã xác minh về sạc nhanh cho điều kiện bạn hỏi.
  - Usage Jev: {"input_tokens": 784, "output_tokens": 275, "cost": 3.2928e-05}; writer: {}
  - Warnings: []

### `evo_variants`

Kỳ vọng: Liệt kê các ID/mẫu Evo có trong catalog, kèm nguồn khi khẳng định.
Kiểm tra: đạt
FAQ cuối ca: 1 mục.

- Lượt 1: `Cho tôi danh sách các mẫu xe Evo`; route `source_lookup`; intent `['variants']`; status `['grounded']`; source IDs `['vinfast_product_evo', 'vinfast_product_evo_grand', 'vinfast_product_evo_grand_limited', 'vinfast_product_evo_grand_lite', 'vinfast_product_evo_grand_premia', 'vinfast_product_evo_lite', 'vinfast_product_evo_lite_neo']`; slots `{"budget_vnd": null, "monthly_income_vnd": null, "daily_km": null, "price_type": "unspecified", "price_context": "catalog_purchase", "charge_type": "unspecified", "vehicles": ["vinfast-evo"], "negated_feature": false}`; 2570.6 ms; decision source `jev`; writer called `True`.
  - Đáp án: Các mẫu đang hoạt động mang tên Evo trong Data v4:<br>- Evo [1]<br>- Evo Grand [2]<br>- Evo Grand Limited [3]<br>- Evo Grand Lite [4]<br>- Evo Grand Premia [5]<br>- Evo Lite [6]<br>- Evo Lite Neo [7]<br>Bạn muốn xem thông tin hoặc so sánh mẫu nào?
  - Usage Jev: {"input_tokens": 766, "output_tokens": 275, "cost": 3.2172e-05}; writer: {"prompt_tokens": 388, "completion_tokens": 98, "total_tokens": 486}
  - Warnings: []
