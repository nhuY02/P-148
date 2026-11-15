# Logic và Jev — runtime hiện hành sau phần17

**Rà logic 2026-10-12:** `source_answers.validate_scope` kiểm xe và điều kiện giá/pin/vùng/sạc đã nêu; sai thì chỉ giữ related_only có cảnh báo và không lưu FAQ. Điều kiện chưa nêu cho phép nhiều fact có nhãn rõ, không ép một loại pin mặc định. Schema3 replay kiểm scope thêm lần nữa; metadata hỏng bị loại an toàn. Social uncertain/provider error đi luồng thường. Giá nearest/filter chỉ giữ xe trong tập kết quả số. Writer kiểm cả dấu âm và chặn PII có định dạng. CLI live đang tắt Tool18; vẫn giữ code/test tool và phép tính giá source. [Log audit và kiểm chứng](description/audit_logic_20261012.md).

**Cập nhật Jev/FAQ theo leader (2026-10-13):** Jev chỉ phân loại intent. Câu độc lập được code precheck cache exact/alias đã xác minh; hit trả không gọi Jev/Writer. Cache miss hoặc lượt phụ thuộc context mới cần intent; complaint không replay FAQ. Miss sau gate chuyển AI source planner với câu gốc/context và `intent_hint` advisory. `review_only`, sai scope/điều kiện/nguồn hoặc hết hạn không được trả cache. [Spec/task](spec/04_jev_decision.md).

**Ranh giới với mask/rule:** `ChatLab.answer(message, require_jev=True)` buộc lượt qua Jev và bỏ qua mọi FAQ. Bộ mask/rule ở ngoài CLI này sẽ quyết định khi nào bật cờ; đường CLI mặc định chưa tích hợp bộ đó.

**Bổ sung mục 3 (2026-10-12):** `source_context` cấp mọi fact catalog, nguyên văn tài liệu chung/xe đã xác định và mục lục tài liệu còn lại. AI yêu cầu `read_ids` hoặc chọn ID chưa mở thì code mở nguyên văn và lập kế hoạch tiếp. Thiếu/related_only/out_of_scope chưa có tool hợp lệ mở full để kiểm coverage; scope unresolved dùng full ngay. Preview không đi vào writer/FAQ. Bảng payload giữ nguyên nội dung/điều kiện/nguồn; feedback lần đầu giữ cho cả lượt. Mở rộng tối đa 2 lần, repair validation mục 2 tối đa 1 lần riêng. [Log](description/17_source_context.md).

## Quyền của các thành phần

| Thành phần | Vai trò |
| --- | --- |
| Parse/session context | Giữ câu gốc, nhận entity/slot/số/đơn vị/vai trò, nối ngữ cảnh đã xác nhận |
| JevIntentClient | Chọn một trong 14 intent; cổng dùng xác suất nhãn, confidence riêng của API chỉ chẩn đoán; không chọn FAQ, fact, nguồn hoặc phép tính |
| FAQ validator | Code exact/alias cache; kiểm status, nguồn, điều kiện, TTL/fingerprint/disputed trước khi đọc answer |
| WriterClient.plan_sources | Nhận câu gốc/context và `intent_hint` advisory; chọn ID chứng cứ, mức đáp ứng và yêu cầu tool |
| source_answers | Cấp catalog/tài liệu có nguồn cho AI, kiểm ID và target VND; tính/xếp giá bằng số |
| EvidenceExecutor | Projection fact cùng điều kiện; QueryFrame executor còn phục vụ fixtures/kiểm lịch sử |
| Tool registry18 | Allowlist ba tool thật, args từ typed refs, inputs/provenance/results/assumptions/warnings |
| AI review | Phân tích chứng cứ; code kiểm status/ID. Tool review sai được repair tối đa1lần |
| compose_grounded/validator | Đề xuất parts/canonical; code giữ số/điều kiện/nguồn/giới hạn, bác bỏ sửa sai |
| Feedback + verified_cache schema3 | Lưu ngay sau kiểm; cache hit trước Vilao, feedback đọc cùng source selection khi miss; reject/disputed/revision; replay nhiều chứng cứ/tool và đúng scope |

## Một đường live

```mermaid
flowchart TD
    A[Người dùng] --> U{Rule bên ngoài yêu cầu Jev?}
    U -->|Có| J[Jev intent + cổng xác suất]
    U -->|Không hoặc chưa nối| E{Câu độc lập, không amount/profile/pending/revision/session?}
    E -->|Có| B[Code precheck social exact rồi grounded exact/verified-alias FAQ]
    B --> D{Cache hợp lệ?}
    D -- Có, không phải complaint --> H[Trả FAQ đã kiểm; không gọi Jev/Writer]
    D -- Miss --> J
    E -->|Không| J
    J -->|Không chắc| C[Code hỏi làm rõ và dừng]
    J -->|smalltalk/out of scope| S[Code/template]
    J -->|complaint| P[AI nhận câu gốc, context và intent_hint; bỏ FAQ]
    J -->|intent nghiệp vụ| P
    P --> V[Code kiểm ID, nguồn và input phép tính]
    V --> G[Tool giá hoặc registry18 tính bằng code]
    G --> R[Giữ phần có nguồn; ghi rõ khi chỉ liên quan]
    R --> W[Writer đề xuất answer_parts và canonical]
    W --> K[Code kiểm nội dung, giữ nguồn và giới hạn]
    K --> T[Trả đáp án; lưu ngay nếu tái sử dụng được; xuất JSON phiên]
    T --> Q{FAQ công khai đủ điều kiện?}
    Q -- Có --> N[Giữ ứng viên trong RAM]
    N --> X[Accept, chuyển câu hỏi hoặc đóng phiên]
    X --> Z[Kiểm lại nguồn rồi commit FAQ]
    Q -- Không --> L[Không lưu FAQ]
```

Luồng Jev/FAQ này nằm logic.py; offline_runtime.py chỉ chạy khi mode=offline. Intent được AI nhận như gợi ý để điều hướng tìm chứng cứ; nó không thay QueryFrame hay bằng chứng. FAQ semantic Jev và AI equivalence không chạy trên runtime CLI. tests/compatibility_fixtures.py dùng riêng để giữ bằng chứng kiểm các nhãn lịch sử, không được CLI import.

Session thuần (chào/nghề/sinh viên) được code xác minh và AI assess_session khi giao diện provider hiện hành có hỗ trợ; nhận dữ kiện trong RAM, không suy thành yêu cầu mua. Dữ kiện tiền qua planner giữ vai trò riêng; QueryFrame session-only xác nhận hồ sơ, không tính tài chính. Recommendation vẫn cần ngân sách mua; không lọc tùy tiện bằng lương.

## Trace

| Dòng | Ý nghĩa |
| --- | --- |
| Jev intent | intent/intent_probability/api_confidence/threshold hoặc mã lỗi provider; không phải quyết định FAQ |
| FAQ gate | exact checks, trạng thái/scope/source validation và lý do cache hit/miss |
| Định tuyến | faq_hit/ai/out_of_scope/session cùng lý do kiểm được; Jev FAQ không được gọi |
| Kế hoạch dùng | query_frame, tool_requests, planner_usage hoặc planner_error |
| Chi tiết | status/operation/route; no_evidence khác lỗi provider. Nhánh review tách status chứng cứ trực tiếp và relevance của phần liên quan |
| AI đánh giá chứng cứ | called/applied, assessment, reason/fallback/repair nếu có |
| AI đọc phản hồi | đánh giá tự nhiên, sự kiện lưu ứng viên trước hoặc revision |
| Tool | request/result, input refs và nguồn, assumptions/warnings, fingerprint/version |
| Model viết | called có gọi, applied đã qua validator; rejected trả code evidence |

Catalog/EvidenceBundle và ToolResult vẫn giữ nguồn. Xe không có dữ liệu không được thay bằng xe khác. Phần liên quan chỉ là phần liên quan; thiếu nguồn không được tự viết fact. Không thấy API thành công không phải bằng chứng không có Data.

## Phiên và FAQ

RAM giữ current_vehicles/profile/pending/last_outcome/tool_inputs/revision. Session JSON có history/latest_state, không nạp lại làm runtime/FAQ. Production schema3 lưu ngay câu công khai có nhiều chứng cứ/tool replay được, kể cả phần liên quan khi giữ cảnh báo. Không lưu PII/thu nhập riêng hay tool phụ thuộc lịch sử. Silence không phải user_confirmed; accept thật mới cập nhật cờ. Reject ngừng hit bản disputed, chỉ cập nhật sau kiểm bản mới. Đổi yêu cầu trong phản hồi không ghi đè FAQ gốc bằng đáp án scope khác. Schema2 event admission còn phục vụ fixtures lịch sử.

## Giới hạn kiểm chứng

Offline vẫn dùng grammar/rules hữu hạn và không admission FAQ. Một số acceptance dùng adapter fixtures lịch sử, không xác nhận model thật. Độ đúng model/chi phí chỉ kết luận theo lượt live có artifact; xem log17. Data chưa có contract tài chính đầy đủ; tool18 mô phỏng khác chính sách vay. Giá điện/xăng thiếu bộ mặc định có nguồn; tool refs vẫn grammar hữu hạn. RAG là shortlist từ khóa12đoạn, không phải đọc toàn corpus.
# FAQ tương đương — runtime bổ sung 2026-10-11

FAQ exact/alias qua validator được code trả cache trước Jev chỉ với câu độc lập không có tiền/hồ sơ hoặc pending/revision/session context. Cache miss hay lượt có context/parameter đi Jev intent trước; Jev chỉ chọn intent, FAQ không chọn bằng Jev. FAQ complaint, `review_only`, hết hạn hoặc sai scope/điều kiện/nguồn không fast-hit. Cache miss sau intent đi tìm evidence trong Data v4; AI không tạo alias paraphrase runtime. Alias lưu sẵn vẫn phải replay scope/nguồn/expiry/hash trước khi hit.
# Writer tự nhiên — bổ sung hiện hành 2026-10-11

Production source/tool: compose_grounded viết canonical/parts tự nhiên; code kiểm numeric/units/entities/date và reviewer riêng kiểm entailment/coverage/canonical equivalent. Lưu đúng lời rewrite cùng proof gắn source replay và original identity. FAQ hit không gọi writer/reviewer. Alias raw/canonical share FAQ;32/FAQ, TTL30ngàykhông dùng, usage/index/cleanup. Same evidence/scope update giữ alias hợp lệ, evidence khác thì clear. Legacy QueryFrame validator còn literal. [Log và giới hạn](description/17_natural_writer.md).
