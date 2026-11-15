# Câu hỏi mở sau REQ-00 — trước khi giao các requirement phụ thuộc

Các câu trả lời cần được ghi rõ trước khi task liên quan bắt đầu. Không dùng dữ liệu mặc định trong `.env.example` hoặc suy luận từ code hiện tại làm quyết định nghiệp vụ.

## Blocker — chốt trước khi triển khai lõi

### OQ-00-01 — Chọn một runtime/backend chuẩn

Hiện có hai đường chạy không khớp:

- `Dockerfile` chạy `app.main:app`; README chỉ `src.main:app`.
- `app/` có intent/rule/LangGraph/persistence pipeline, classifier dùng OpenAI-compatible API.
- `src/api/routes.py` nhập `src.agent.orchestrator.respond`, nhưng `src/agent/` hiện không có Python source; chat endpoint trong `src/api/endpoints/chat.py` vẫn TODO.
- `app/` và `src/` có persistence, config, auth và tool patterns riêng.

**Cần quyết định:** chọn `app/` làm runtime để tiếp tục và dọn thống nhất tài liệu/entrypoints, hay khôi phục/chọn `src/` Agent V2 làm nền. Không triển khai REQ-01…REQ-16 như thể hai nhánh là một codebase thống nhất trước khi chốt.

**Đề xuất để review:** chọn một nhánh chuẩn; giữ API tương thích cần thiết, không copy song song logic từ nhánh còn lại. Việc chọn không được thực hiện tự động trong REQ-00.
>> đã chọn app/ 

### OQ-00-02 — Jev/TypeSafe API — đã giải quyết cho REQ-06

User đã cung cấp cấu hình TypeSafe/OpenRouter qua `TYPESAFE_API_KEY`, `TYPESAFE_API_URL` và `TYPESAFE_MODEL_NAME`; secret chỉ được đọc từ `.env`, không ghi vào tài liệu hoặc log. Tài liệu OpenRouter xác nhận endpoint `POST https://openrouter.ai/api/alpha/decisions`, Bearer authentication, model Jev và request gồm `model`, `state`, `questions`. Câu hỏi `choice` trả `choice`, `probabilities` và `confidence`; confidence là thuộc tính riêng, không nhất thiết bằng xác suất của intent đứng đầu. Adapter REQ-06 kiểm tra schema trước khi trả kết quả.

Timeout cấu hình bằng `TYPESAFE_TIMEOUT_SECONDS`; lỗi HTTP/transport, gồm 429 và 5xx, được chuẩn hóa và đi vào nhánh hỏi lại, không đoán intent. OpenRouter không được khóa bằng một ngưỡng rate limit số cố định trong adapter; quota hiện hành do provider quản lý. Test adapter dùng HTTP mock, không gọi API thật hoặc xác minh số dư/hiệu lực key.

### OQ-00-03 — Quyền truy cập chat/session và nhân viên

- `app` chat dùng `session_id` phía client; `GET /sessions/{session_id}` trả state mà không thấy kiểm tra ownership/auth trong endpoint.
- Staff API trong `app` dùng `STAFF_API_KEY`; `src` có JWT + role `staff`. Đây là hai cơ chế khác nhau.
- Frontend request mang `session_token`, nhưng trong handler `app` hiện chỉ trả lại token đó, không thấy validation.

**Cần quyết định:** cơ chế auth chuẩn cho staff và cách ràng buộc anonymous/user chat với session (JWT/ownership hay signed session token). Mặc định an toàn cho session không xác thực: không cho đọc state phiên chỉ bằng ID. Không để staff endpoints công khai.

**Trạng thái sau REQ-13:** staff endpoint dùng `STAFF_API_KEY` và fail-closed khi trống; `/sessions/{id}` bị từ chối, và API không cho tiếp tục conversation đã lưu khi chưa có ownership validator. `session_token` từ client chưa được xác minh và không được coi là credential. Multi-turn qua HTTP vẫn bị chặn đến khi chủ dự án chọn issuer/ownership scheme; chưa tự tạo auth mới.

## Blocker trước nghiệp vụ tính toán/slots

### OQ-00-04 — Giải thích tiền và ngân sách

Parser trong `app` hiện chuyển số tiền nhận dạng được trực tiếp thành `budget_million`; chưa phân biệt `amount_candidate`, ngân sách mua, tiền trả góp/tháng và tiền cọc. Prompt hiện phân biệt những slot này nhưng ví dụ và ngôn ngữ tự nhiên có thể nhập nhằng.

**Cần chốt:** câu nào đủ bằng chứng để gán `purchase`, `per_month`, `deposit`; với “tôi có 8 triệu một tháng” có bắt buộc hỏi lại không; có cho phép chỉ nói “tầm 15 triệu” được hiểu là ngân sách mua xe trong ngữ cảnh đang tư vấn không.

### OQ-00-05 — Nguồn và giá trị assumptions

Không có `config/assumptions.json`. `.env.example` có giá điện/xăng, tiêu thụ, down-payment, tenor, APR mặc định nhưng `docs/OPEN_QUESTIONS.md` nói đây là giả định, chưa được business xác nhận.

**Cần cung cấp/xác nhận:** giá điện/xăng và ngày hiệu lực, mức tiêu thụ xe xăng, APR/phí/tiền trả trước/kỳ hạn, nguồn và ngày hiệu lực; xác nhận phương pháp tính và thành phần chi phí sở hữu. Config không còn giá trị mẫu; tool chỉ chấp nhận assumption runtime khi có cả `CALCULATION_ASSUMPTIONS_SOURCE` và `CALCULATION_ASSUMPTIONS_EFFECTIVE_DATE`. Trước khi đủ cấu hình, output là `not_configured`, không được trình bày như chính sách hoặc báo giá thật.

## Câu hỏi cần đóng trước các tính năng liên quan

### OQ-00-06 — Canonical data paths và bảng giá

Prompt ghi `data_v4/vehicles.json` và `data_v4/policies.json`; dữ liệu hiện có ở `data_v4/structured/vehicles.json` và `data_v4/policies/policies.json`. Catalog nested, có 19 xe, `as_of=2026-10-09`; policy có 5 record. `docs/OPEN_QUESTIONS.md` cũng xác nhận cấu trúc `pricing.offers[]` và `ranges[]`.

**Đề xuất:** coi các file nested hiện có là canonical; sửa adapter/spec cho khớp, không tạo bản sao phẳng. Xác nhận nếu có nguồn `data_v4` mới hơn hoặc file khác được chủ dự án xem là chuẩn.

### OQ-00-07 — Complaint keywords và trường hợp ngoài phạm vi

Không thấy `config/complaint_keywords.json`; `app/nlu/rules.py` hiện dùng cụm từ hard-coded và một số tín hiệu complaint chỉ được nhận khi có entity xe/ngữ cảnh. `smalltalk`, prompt injection và ngoài phạm vi cũng đang được xử lý bằng rule.

**Cần chốt:** danh sách/tệp cấu hình complaint chuẩn và rule ưu tiên; danh sách từ chối bắt buộc; phạm vi hỗ trợ các nội dung liên quan nhưng không phải mua xe (bảo trì/an toàn pin/bảo hành). Không nên chặn mọi câu chỉ vì chứa một cụm “ignore rules” nếu phần yêu cầu nghiệp vụ còn hợp lệ.

### OQ-00-08 — Showroom, xe bán chạy và dữ liệu vận hành

`data/operational/dealer_locations.json` không có; tool hiện chỉ trả liên kết chính thức đã xác minh `https://vinfastauto.com/vn_vi/he-thong-showroom-dai-ly`, cấu hình qua `SHOWROOM_DIRECTORY_URL`, không dựng địa chỉ local. Catalog chưa gắn nhãn mẫu “bán chạy” làm căn cứ; `.env.example` có `BEST_SELLING_MODEL` rỗng.

**Cần cung cấp/xác nhận:** nguồn/tiêu chí và thời gian cập nhật xe bán chạy; có chấp nhận hỏi model cho so sánh xe xăng nếu không có mặc định hay không. Không tự chọn model bán chạy.

### OQ-00-12 — Quy trình thanh toán

Data V4 hiện không có policy/quy trình thanh toán canonical. Tool `get_payment_process_info` trả `unavailable` thay vì dựng các bước, phương thức thanh toán hoặc điều kiện đặt cọc.

**Cần cung cấp:** tài liệu quy trình thanh toán chính thức, phạm vi áp dụng (xe máy điện, đặt hàng/đặt cọc, online/tại showroom), ngày hiệu lực và nguồn provenance trước khi mở tool thành câu trả lời nghiệp vụ.

### OQ-00-09 — Lưu trữ hội thoại, PII, mã hóa và retention

`app.persistence` redacts phone/ID theo regex khi lưu message/state/ticket; session state vẫn có thể chứa thông tin khác. Chưa thấy retention/xóa hoặc application-level encryption/key management. Database infra encryption được nhắc trong `docs/OPEN_QUESTIONS.md` nhưng chưa có quyết định dự án.

**Cần chốt:** có cần lưu raw chat để thực hiện memory/history không; dữ liệu nào cho phép lưu/chuyển nhà cung cấp; retention/xóa; yêu cầu mã hóa ở ứng dụng hay chấp nhận mã hóa tại DB/deployment; dữ liệu tối thiểu được đưa vào handoff. Không thu thập số điện thoại/giấy tờ nếu workflow chưa cần.

### OQ-00-10 — Eval source và độ bao phủ

`eval/cases.jsonl` có 57 case authored, nhưng file test gốc `bo_cau_hoi_test_ViVi.docx` (44 câu và 7 hội thoại) được `docs/OPEN_QUESTIONS.md` ghi là không có. Không thể khẳng định eval hiện có tương đương toàn bộ case gốc.

**Cần cung cấp hoặc xác nhận:** file nguồn chuẩn, hoặc chấp thuận 57 case hiện có làm bộ baseline tạm để mở rộng. Có thể viết unit/integration tests từ đặc tả hiện tại trước khi đóng câu hỏi này, nhưng báo cáo eval không được tuyên bố coverage của file đang thiếu.

### OQ-00-11 — Auth/migration/persistence chuẩn

`app.persistence` tự `create_all`; `src/` có cấu hình Alembic nhưng chưa có revision migration. Database có SQLite mặc định trong một nhánh và PostgreSQL qua env; hai schema không đồng nhất.

**Cần chốt:** runtime chuẩn ở OQ-00-01 sẽ dùng schema/migration nào; SQLite có chỉ dành cho dev/test không; PostgreSQL bắt buộc ở production không; quy trình deploy migration. Không tạo thêm bảng ở cả hai nhánh.

**Trạng thái sau REQ-13/16:** app runtime có Alembic config và baseline riêng tại `app/alembic.ini`; root `alembic.ini` vẫn thuộc `src/`. SQLite mặc định tiện cho local; production engine/backup/migration window và rollback cần chủ dự án xác nhận. Migration startup hiện nâng schema lên `head`.

## Câu hỏi đã có căn cứ trong repo, không hỏi lại

- RAG/vector database không thuộc MVP prompt hiện tại; dù corpus/chunks tồn tại, không cài vector store cho chuỗi requirement này.
- Không có dữ liệu dealer local; phương án hiện được tài liệu ghi nhận là link showroom chính thức và hỏi tỉnh/thành.
- Không có nguồn assumption chuẩn và không có tuổi tối thiểu; không được tự phỏng đoán eligibility của khách.
- Test phải chạy offline/fake mặc định; `tests/conftest.py` có provider tripwire cho pytest.

## Quy tắc cập nhật

Khi một câu được trả lời bằng tài liệu hoặc quyết định của chủ dự án, ghi quyết định + nguồn/người xác nhận + ngày; chuyển câu đó khỏi blocker và cập nhật requirement bị ảnh hưởng. Không xóa lịch sử quyết định đã dùng trong code.
