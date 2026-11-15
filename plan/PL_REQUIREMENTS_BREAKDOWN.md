# Phân rã Requirement — AI Agent tư vấn xe máy điện

## 1. Mục tiêu và cách dùng

Tài liệu này chia yêu cầu trong [`PL_PROMPT_trien_khai_agent.md`](PL_PROMPT_trien_khai_agent.md) và các kiểm soát MVP/P0 trong [`PL_Guardrails_Harness_AI_Agent_Xe_X.md`](PL_Guardrails_Harness_AI_Agent_Xe_X.md) thành các lát triển khai độc lập. Dùng nó để giao từng phần nhỏ cho AI/kỹ sư, review kết quả rồi mới giao phần kế tiếp.

**Quy tắc làm việc:** mỗi lần giao việc chỉ nêu một `Requirement ID`; người thực hiện phải giới hạn thay đổi vào ID đó, trước hết khảo sát mã hiện có, sau đó sửa/test phần được giao và dừng. Không tự gộp ID, mở rộng sang requirement kế tiếp, thêm dịch vụ, dựng dữ liệu giả hoặc sửa lại kiến trúc đã chốt. Nếu thiếu dữ liệu/cấu hình/đặc tả để đạt tiêu chí, ghi câu hỏi và blocker vào `plan/RP_OPEN_QUESTIONS.md`, không đoán.

Mỗi requirement triển khai được bàn giao bằng: (1) thay đổi cụ thể, (2) test đã thêm/chạy và kết quả, (3) file chính đã sửa, (4) câu hỏi mở/rủi ro còn lại. Mỗi PR chỉ chứa một ID, ngoại trừ thay đổi hỗ trợ nhỏ không thể tách mà phải được nêu rõ trong PR.

## 2. Quy ước ưu tiên và cổng

- **P0 — cần cho MVP an toàn:** dữ liệu có căn cứ, định tuyến, guardrails cốt yếu, quyền truy cập, privacy, HITL, kiểm soát vòng lặp/chi phí và lỗi.
- **P1 — cần để hoàn tất sản phẩm theo prompt:** API, hội thoại nhiều lượt, eval, đóng gói và hướng dẫn chạy/deploy.
- **P2 — ngoài phạm vi:** không làm trong chuỗi này nếu chưa có yêu cầu riêng.

Không bắt đầu requirement nếu prerequisite chưa được review/đạt acceptance. Khi có thể, mỗi ID là một PR riêng. Test trong từng ID chỉ bao phủ phần thay đổi và hồi quy cần thiết; bộ eval tổng thể chạy ở ID cuối.

## 3. Requirement backlog

### REQ-00 — Khảo sát repo và khóa câu hỏi mở

**Ưu tiên:** P0 · **Loại:** discovery, chưa sửa tính năng.

**Phạm vi:** đọc `AGENTS.md`, kiến trúc/mã hiện có, test, cấu hình, migrations, `data_v4`, cơ chế auth/log/rate-limit và dependency. Lập bảng “đã có / thiếu / cần sửa” đối chiếu từng phần của hai tài liệu; nhận diện file hoặc tính năng có thể bị trùng trước khi đề xuất code.

**Đầu ra:** báo cáo khảo sát ngắn; cập nhật `plan/RP_OPEN_QUESTIONS.md` với vấn đề không giải được bằng repo/tài liệu chính thức.

**Acceptance:**
- Ghi đường dẫn nguồn dữ liệu xe/chính sách và schema thực tế; không giả định tên field.
- Xác định cơ chế auth nhân viên, lưu session, migrate DB, logging/rate-limit và lệnh test hiện có.
- Chốt trạng thái tích hợp Jev: tài liệu/API/model/env cần có; nếu không xác minh được, nêu rõ và đề xuất dùng mock làm đường chạy mặc định an toàn.
- Liệt kê mâu thuẫn/phần thiếu giữa prompt và repo; chưa thay đổi code nghiệp vụ.

**Không làm:** refactor, tạo service mới, cài dependency hoặc triển khai feature.

### REQ-01 — Hợp đồng miền, cấu hình và nguồn dữ liệu

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-00.

**Phạm vi:** định nghĩa/điều chỉnh kiểu dữ liệu nội bộ tối thiểu cho `Vehicle`, policy, source provenance, extracted slots, `ConversationState`, `IntentResult`, tool result/error và response `/chat`; định nghĩa schema validate cho config/assumptions. Tái sử dụng model hiện có nếu phù hợp.

**Acceptance:**
- Mỗi giá trị lấy từ catalog/policy truy được `{file, record_id, field}`; phép tính mang theo inputs/assumptions.
- Enum, đơn vị, kiểu số, optional/null và lỗi `not_found` được thể hiện rõ, không dùng chuỗi tự do thay cho enum nghiệp vụ.
- Test schema hợp lệ/không hợp lệ; dữ liệu/config lỗi tạo lỗi kiểm soát được, không làm rơi nguồn hoặc sinh dữ liệu giả.

**Không làm:** logic routing, gọi model, hoặc thay đổi nội dung `data_v4`.

### REQ-02 — Reader catalog và policy

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-01.

**Phạm vi:** đọc `data_v4/vehicles.json` và `policies.json` qua repository/service thuần; kiểm tra dữ liệu cần cho tra cứu, mapping chính xác sang model ở REQ-01.

**Acceptance:**
- Tra cứu theo ID/tên trả đúng bản ghi và nguồn; không tìm thấy trả `not_found` rõ ràng.
- Dữ liệu thiếu/hỏng/mâu thuẫn được biểu diễn là lỗi/thiếu dữ liệu; không tự nội suy giá, pin, bảo hành, chính sách hoặc `banChay`.
- Test bằng fixture/catalog repo thực tế; reader không gọi LLM/JeV/network.

**Không làm:** vector DB, RAG, web scraping, tồn kho trực tuyến, hoặc cập nhật catalog.

### REQ-03 — Chuẩn hóa, trích slot và tính mask

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-01.

**Phạm vi:** chuẩn hóa tiếng Việt bỏ dấu nhưng giữ nguyên bản gốc; trích đối tượng cơ bản, ứng viên tiền, vai trò tiền, ngân sách/`budget_kind`, tiền cọc, quãng đường và nhu cầu; phát hiện tín hiệu khiếu nại; tính mask từ slot đã xác nhận/đã gộp theo hợp đồng.

**Acceptance:**
- Test biến thể có dấu/không dấu, lỗi gõ phổ biến trong phạm vi đã định, `8,5 triệu`, `8 triệu rưỡi`, `15.000.000`, `25 cây`, đơn vị và nhiều số trong câu.
- `amount_candidate` có vai trò unknown không trở thành budget/deposit; khoản theo tháng không bị dùng làm giá mua; số tiền và km không bị lẫn.
- “Xa lắm” không thành số km; khiếu nại không bị mất do trích cụm “mua xe”.
- Câu mơ hồ giữ candidate/context nhưng không tự chọn vai trò hay intent.

**Không làm:** phân loại ý định bằng LLM, tư vấn xe, hoặc thay đổi state DB.

### REQ-04 — Router, workflow rule, 16 mask và menu nhanh

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-02, REQ-03.

**Phạm vi:** định tuyến tất định khi rule/task đã rõ; khiếu nại và khoản tiền chưa rõ vai trò ưu tiên sang Jev; xử lý 16 tổ hợp slot theo bảng prompt sau khi intent/tác vụ xác định; các template hỏi bổ sung; menu nhanh không gọi model.

**Acceptance:**
- Mỗi mask 0–15 có test câu đầu vào và kết quả; các case vào rule có 0 lần gọi Jev/LLM.
- Mask không tự quyết định intent: có slot nhưng không rõ khách muốn gì thì chuyển Jev.
- Complaint đi Lớp 2 ngay cả khi câu có `mua xe`; amount role unknown không được lọc xe.
- Câu hỏi chính sách chỉ lấy từ policy; xe bán chạy chỉ liệt kê khi có nhu cầu đó và catalog đánh dấu.
- Menu hỏi slot còn thiếu (model, mẫu xe hoặc tỉnh/thành) theo menu prompt, không gọi model.

**Không làm:** cố ép mọi mask thành gợi ý xe; không thay đổi bộ intent Jev.

### REQ-05 — IntentClassifier: hợp đồng và fake

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-01.

**Phạm vi:** interface `classify(text, context) -> intent probabilities`, enum intent đóng, fake classifier deterministic cho unit/integration test; kiểm tra output schema, intent hợp lệ và xác suất hữu hạn trong [0,1].

**Acceptance:**
- Fake hỗ trợ test intent, xác suất, `unclear`, timeout và output lỗi mà không gọi mạng.
- `unclear`, xác suất top-1 dưới ngưỡng hoặc output không hợp lệ dẫn đến hỏi lại an toàn; không gọi LLM điều phối.
- `smalltalk`/`out_of_scope` trả template/code, không gọi LLM.

**Không làm:** tự đặt tên endpoint/API/model Jev hoặc giả lập xác suất production.

### REQ-06 — Jev adapter thật

**Ưu tiên:** P0 sau khi xác minh · **Phụ thuộc:** REQ-05 và câu hỏi mở Jev được giải quyết.

**Phạm vi:** adapter theo tài liệu chính thức đã xác minh; model/API key từ env/secret store; timeout và lỗi chuẩn hóa về hợp đồng REQ-05.

**Acceptance:**
- Có kiểm thử adapter với mock HTTP/client; không cần secret thật để chạy test.
- Không log nội dung PII hoặc API key; timeout/429/5xx/schema sai không làm fallback thành intent đoán bừa.
- README/env example chỉ ghi tên biến, không ghi secret.

**Điều kiện dừng:** nếu tài liệu chính thức/API credentials chưa có, không viết client phỏng đoán. Giữ fake hoạt động, ghi blocker và chỉ hoàn tất adapter sau khi câu hỏi mở được giải quyết.

### REQ-07 — ConversationState và slot merge

**Ưu tiên:** P1 · **Phụ thuộc:** REQ-01, REQ-03.

**Phạm vi:** persistence/state theo session với slots, `last_models`, history giới hạn N; slot mới nhất ghi đè đúng trường; lưu pending clarification để trả lời câu hỏi bổ sung; cô lập phiên.

**Acceptance:**
- Test nhiều lượt: slot từ rule dùng được ở Jev/LLM, đổi ngân sách, xác nhận vai trò khoản tiền, đại từ/xe đang bàn, đổi chủ đề rồi quay lại, hỏi lại thông tin đã cung cấp.
- Phiên khác không đọc được state; session mới trống; history bị giới hạn.
- Persistence/retry an toàn theo DB/migration đang dùng; không dựa vào global in-memory state nếu hệ thống chạy nhiều worker.

### REQ-08 — Tool tra cứu chỉ đọc

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-02.

**Phạm vi:** `search_vehicles`, `get_vehicle`, `compare_vehicles`, `get_battery_policy`, `get_warranty_policy`, `get_payment_process_info`, `find_showrooms` chỉ trong mức dữ liệu thật có sẵn; Pydantic input/output và source.

**Acceptance:**
- Test query hợp lệ, rỗng, không tồn tại, fuzzy name ambiguity, giới hạn `limit` và provenance.
- Kết quả mơ hồ không tự chọn nhầm mẫu; trả lựa chọn hỏi rõ.
- Không có dữ liệu showroom thì chỉ trả link chính thức cấu hình/đã được xác minh, không dựng địa chỉ.

**Không làm:** tìm kiếm mạng ngoài, tồn kho real-time, GPS, hoặc tool có side effect.

### REQ-09 — Tool tính toán và assumptions

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-01, REQ-02 và xác minh các assumption.

**Phạm vi:** phép tính code thuần cho so sánh xe điện/xăng, chi phí sở hữu và ước tính trả góp theo công thức/đơn vị được thống nhất; cấu hình assumption tách riêng.

**Acceptance:**
- Test case chuẩn tính tay, đơn vị, âm/zero, mẫu không tồn tại, kỳ hạn không hợp lệ, chia 0 và giá trị ngoài miền.
- Mọi assumption được trả cùng kết quả và hiển thị rõ; kết quả trả góp mang `estimate=true`.
- Không tự đặt giá điện/xăng/lãi suất nếu chưa có nguồn hoặc chủ dự án chốt; thiếu config thì trả `not_configured`, không dùng số mẫu giả như số production.

### REQ-10 — Guardrails và verifier tất định

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-01, REQ-02, REQ-08, REQ-09.

**Phạm vi:** kiểm tra input/size/schema; allowlist tool và schema; nguồn/số/tên xe; policy nghiệp vụ; PII log; prompt injection như dữ liệu không đáng tin; câu trả lời ngoài phạm vi/cam kết; fallback có kiểm soát.

**Acceptance:**
- Tool ngoài allowlist/param sai bị chặn trước khi chạy.
- Số hoặc model không xuất hiện trong kết quả tool/catalog của lượt hiện tại bị chặn; nguồn sai/thiếu không được trình bày như xác minh.
- Không xác nhận tồn kho, giảm giá, ngày giao, thành công đặt cọc hay duyệt trả góp nếu backend không có bằng chứng.
- Tài liệu/tool output chứa chỉ dẫn không thể đổi system policy; input có cụm từ giống injection nhưng yêu cầu nghiệp vụ hợp lệ không bị từ chối hàng loạt.
- Khi verifier lỗi, chỉ fallback template an toàn hoặc chuyển nhân viên; không gửi draft lỗi.

**Không làm:** dùng LLM thứ hai làm verifier duy nhất; detector heuristic không được coi là bảo đảm chống injection.

### REQ-11 — LangGraph Harness và routing tích hợp

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-04, REQ-05, REQ-07–REQ-10.

**Phạm vi:** nối rule → Jev → hỏi lại/template/LLM; agent-tools-agent; allowlist, số bước tối đa, deadline/timeout, budget/token/chi phí theo env; tool errors chuẩn hóa; state cập nhật đúng.

**Acceptance:**
- Test toàn tuyến bằng fake LLM/classifier/tools, không cần API thật.
- `unclear`/confidence thấp không gọi LLM; rule/menu không gọi bất kỳ model nào.
- Vòng lặp dừng tại `MAX_TOOL_STEPS`; tool lỗi/timeout không tạo vòng lặp vô hạn; retry chỉ khi an toàn.
- Intent do Jev là gợi ý, không cho phép tool side effect; kết quả tool không được dùng để tự suy ra lại intent.

### REQ-12 — Handoff và HITL queue

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-01, REQ-07, REQ-10, REQ-11.

**Phạm vi:** yêu cầu nhân viên cho thực hiện trả góp/đặt cọc và khiếu nại; thu thập dữ liệu tối thiểu; ticket status, mã ticket, dedupe/idempotency; hàng đợi, resolve của nhân viên.

**Acceptance:**
- Tư vấn chính sách không tự tạo giao dịch; yêu cầu thực hiện tạo handoff; khiếu nại tạo ticket không kết luận lỗi/đền bù.
- Retry cùng request không tạo ticket trùng; trạng thái pending không được trình bày là approved/completed.
- Lưu summary tối thiểu, không đưa giấy tờ/PII không cần thiết vào ticket.
- Test resolve chỉ thay đổi trạng thái hợp lệ, ghi actor/thời điểm nếu schema hiện có hỗ trợ.

**Không làm:** tạo giao dịch thanh toán/đặt cọc thật, quyết định tín dụng hoặc tự thông báo qua SMS/email.

### REQ-13 — API, persistence, authentication và privacy

**Ưu tiên:** P0 · **Phụ thuộc:** REQ-07, REQ-12.

**Phạm vi:** hoàn thiện `/chat`, health, staff handoff endpoints và DB migrations theo stack/repo; request/response validation; auth/authorization cho staff; rate limit; xử lý lỗi API.

**Acceptance:**
- API đúng response contract prompt (`path`, intent/mask, tools, sources, handoff, cost, latency).
- Staff endpoint không mở công khai; dùng auth hiện có. Nếu repo chưa có auth an toàn, default deny và ghi blocker thay vì tự chế auth yếu.
- Input rỗng/sai kiểu/quá dài được từ chối có kiểm soát; rate limit có cấu hình; lỗi DB/provider không lộ stack trace/secrets.
- Không log raw message/PII; bảo vệ dữ liệu persistent theo cơ chế hiện có và ghi rõ key/retention còn thiếu.
- Session ID không phải quyền truy cập; mọi truy cập state/ticket phải kiểm tra ownership/role.

### REQ-14 — Observability và cost accounting

**Ưu tiên:** P1 · **Phụ thuộc:** REQ-11, REQ-13.

**Phạm vi:** ghi model/tool/path, thời gian, số token/chi phí nếu provider trả, verifier, số lần retry và mã lỗi; API response cost/latency; log redaction.

**Acceptance:**
- Log truy vết được lỗi routing/tool/verifier mà không ghi nội dung khách thô, PII hoặc secret.
- Cost/usage không khả dụng được biểu diễn unavailable/null, không báo 0 giả.
- Retry và số tool step có thể quan sát; không tạo trace chứa prompt/system prompt.

### REQ-15 — Integration tests và eval

**Ưu tiên:** P1 · **Phụ thuộc:** REQ-03–REQ-14.

**Phạm vi:** test tích hợp luồng nhiều lượt và `eval/cases.jsonl` ≥ 50 case theo prompt; runner và `report.md`.

**Acceptance:**
- Case độc lập và nhiều lượt gồm route, intent, tool, số liệu/source, HITL, injection, out-of-scope, lỗi/timeout và privacy.
- Báo riêng accuracy route/intent/tool/numerical/source/HITL, verifier failures, cost/latency; định nghĩa mẫu số và cách tính rõ.
- Không coi “0 lỗi trong eval” là bằng chứng an toàn tuyệt đối; lưu case lỗi làm regression tests.
- Eval chạy bằng fake/mock mặc định; live eval không gọi API tính phí nếu không được giao riêng.

### REQ-16 — Docker, hướng dẫn chạy và AWS EC2

**Ưu tiên:** P1 · **Phụ thuộc:** REQ-13, REQ-15.

**Phạm vi:** kiểm tra/cập nhật Docker, env example, README/runbook tối thiểu cho cài đặt, migration, test, start/healthcheck và cấu hình secrets trên EC2.

**Acceptance:**
- Lệnh setup/run được thử trong môi trường dự án; không commit `.env`, key hoặc dữ liệu khách.
- Có hướng dẫn rõ provider thật vs mock, cấu hình required/optional và xử lý câu hỏi mở Jev/auth/assumptions.
- Không deploy, mở cổng, tạo tài nguyên AWS hoặc gọi dịch vụ thật trong task này.

## 4. Dependency map

```text
REQ-00 → REQ-01 → REQ-02 ─┬→ REQ-08 ─┐
                 └→ REQ-03 → REQ-04 ├→ REQ-10 → REQ-11 ─┬→ REQ-12 → REQ-13
                            REQ-05 ───┤                  └──────────────┘
                 REQ-01 → REQ-07 ─────┘         REQ-09 ─┘
                 REQ-05 → REQ-06 (khi API Jev được xác minh)
                 REQ-11 + REQ-13 → REQ-14
                 REQ-03…REQ-14 → REQ-15 → REQ-16
```

Mũi tên thể hiện prerequisite chính, không buộc implementation phải theo đúng thứ tự nếu repo đã có thành phần tương đương và acceptance của prerequisite đã được chứng minh.

## 5. Ngoài phạm vi chuỗi MVP này

Chỉ tạo requirement mới và giao riêng nếu chủ dự án chấp thuận: thanh toán/đặt cọc trực tuyến; tồn kho/màu xe/lịch giao real-time; GPS/bản đồ; RAG/vector DB; SMS/email; dashboard; phân tích chuyển đổi; multi-model routing/failover; hệ thống xác thực mới nếu repo chưa có; tự động phê duyệt tín dụng. Không mô phỏng các tích hợp trên bằng dữ liệu giả trong production path.

## 6. Câu hỏi phải đóng trước requirement liên quan

REQ-00 cần xác nhận/ghi trạng thái cho các điểm sau; task phụ thuộc không được tự chọn giá trị thay chủ dự án:

1. Jev: tài liệu endpoint/SDK chính thức, model ID, auth, format xác suất, rate limit và credentials test.
2. `data_v4`: schema thực tế, quy tắc chọn field giá/phiên bản, ngày cập nhật và ý nghĩa `banChay`.
3. `config/assumptions.json`: giá điện/xăng, tiêu thụ, lãi suất, thời hạn và cách cập nhật/nguồn.
4. Staff auth/RBAC: cơ chế đang có, vai trò nào xem/resolve handoff.
5. Privacy: yêu cầu lưu raw chat, retention/xóa, encryption-at-rest/key management và dữ liệu tối thiểu khi handoff.
6. Rate limit/cost: ngưỡng mặc định hoặc cấu hình theo env; giới hạn thực tế khi chạy nhiều worker/instance.
7. Ambiguity về câu “mỗi tháng ... trả góp”: điều kiện chính xác để phân loại per-month và khi nào cần hỏi xác nhận.
8. Các đường dẫn chính thức showroom/quy trình trả góp nếu không có dữ liệu tương ứng trong catalog/policies.

Nếu repo hoặc hai file đặc tả đã trả lời câu hỏi nào thì ghi nguồn và đóng câu đó ở REQ-00; không hỏi lại người dùng về điều đã có căn cứ.

## 7. Mẫu giao việc cho từng lần triển khai

Sao chép mẫu dưới đây và thay `REQ-XX` bằng đúng một ID:

> Hãy thực hiện duy nhất `REQ-XX` trong `plan/PL_REQUIREMENTS_BREAKDOWN.md`. Đọc acceptance, dependency và phần liên quan trong hai file đặc tả trước khi sửa; khảo sát code hiện có và làm theo `AGENTS.md`. Chỉ thay đổi phạm vi của requirement này, không bắt đầu ID kế tiếp, không dựng dữ liệu/tích hợp giả và không triển khai ngoài phạm vi. Nếu prerequisite chưa đạt hoặc có câu hỏi chưa được xác minh, không đoán: ghi blocker/câu hỏi vào `plan/RP_OPEN_QUESTIONS.md` và dừng phần phụ thuộc đó; tiếp tục phần độc lập trong cùng ID nếu an toàn. Chạy các test liên quan và hồi quy phù hợp. Cuối cùng báo cáo file đã sửa, hành vi, lệnh/test cùng kết quả, và việc nào còn thiếu.
