# Kế hoạch tái cấu trúc agent sang LLM tool calling

Ngày: 2026-10-15. Phạm vi: backend phục vụ `/chat`, `/api/v1/chat`, `/api/v1/chat/stream`.
Trạng thái: đã triển khai runtime native, registry, adapter API/state, kiểm thử offline và smoke provider thật. Xem `docs/native-tool-calling.md` và `reports/native_tool_implementation.md` để biết kết quả và giới hạn nghiệm thu. Chưa tuyên bố hoàn tất tập eval nghiệp vụ đầy đủ hoặc xóa runtime legacy.

## 1. Mục tiêu và quyết định kiến trúc

LLM đọc câu hỏi, lịch sử và mô tả tool để tự chọn tool, tham số, thứ tự gọi, hỏi lại hoặc trả lời. Python chịu trách nhiệm kiểm tra và thực thi, quản lý trạng thái, ngân sách và xác minh câu trả lời.

Xây runtime mới cạnh runtime cũ, dùng lại API và implementation tool hiện có. Không chỉ thay chuỗi `if/elif` bằng dictionary: làm vậy vẫn là code chọn tool theo intent.

Giai đoạn đầu giữ adapter Chat Completions hiện có và bổ sung native tool calling để giảm phạm vi thay đổi. Kiểm tra khả năng hỗ trợ tools, định dạng schema và kết quả của model/base URL thực tế trước khi bật. Không mặc định provider tương thích đầy đủ chỉ vì endpoint cùng tên. Chuyển API/provider là hạng mục độc lập nếu cần.

Jev/GPT classifier có thể tiếp tục phục vụ đo lường hoặc luồng legacy; không được khóa danh sách tool hoặc chặn câu hỏi nghiệp vụ trước LLM trong runtime mới. Các ràng buộc xác thực, quyền và tác vụ ghi vẫn do hệ thống áp dụng.

## 2. Các điểm cần thay

| Hiện tại | Thay đổi |
|---|---|
| `app/graph.py::_intent`, `_gate` quyết định đường đi nghiệp vụ trước LLM | Context builder đưa câu gốc, lịch sử, dữ kiện và thông tin chưa chắc chắn cho LLM; chỉ preflight kỹ thuật/quyền được kết thúc sớm |
| `app/graph.py::_execute` chọn tool theo intent, reason và keyword | LLM trả native tool calls; executor tra registry theo tên đã được kiểm tra |
| `app/executor.py::phrase` chỉ viết từ kết quả đã chọn | Model adapter hỗ trợ cả lượt chọn tool, tiếp nhận tool result và lượt trả lời cuối |
| `tool_results` là dict theo tên tool | Danh sách invocation theo `tool_call_id`, giữ đủ nhiều lần gọi cùng tool |
| `process()` dựng memory/cards/metrics theo intent và tên tool | Adapter tạo phản hồi từ kết quả thực thi và entity đã xác minh; intent chỉ còn metadata tương thích |
| Budget hiện cộng theo classifier/executor/retry | Ledger ghi nhận từng model request, tool invocation, repair và lỗi |
| Tool schema trong `guardrails.py`, function ở nơi khác | Registry là nguồn khai báo chung cho tên, mô tả, schema, handler, quyền và timeout |

`app/agent/contracts.py` đã tồn tại và có nhãn Agent V2: kiểm tra nơi dùng trước khi thêm contract mới. Không ghi đè hoặc đổi ý nghĩa contract công khai đang có. File báo cáo `plan/RP_agent_architecture.md` giữ nguyên.

## 3. Luồng đích

```mermaid
flowchart TD
  A[API: xác thực và ownership] --> B[Load memory và dựng context]
  B --> C[LLM: messages và tool schemas]
  C --> D{Kết quả model}
  D -->|tool calls| E[Validate schema, quyền, budget và dữ kiện]
  E --> F[Execute registry handler]
  F --> G[Append tool results theo tool_call_id]
  G --> C
  D -->|câu trả lời hoặc hỏi lại| H[Verify với evidence và yêu cầu gốc]
  H -->|đạt| I[Adapter API, memory, cards và persist]
  H -->|cần sửa, còn budget| J[Repair có giới hạn]
  J --> H
  H -->|không đạt hoặc hết budget| K[Phản hồi giới hạn theo evidence đã có]
  K --> I
```

LLM được phép không gọi tool khi chào hỏi hoặc hỏi làm rõ. Câu khẳng định về giá, thông số, chính sách và kết quả tính toán phải có evidence hợp lệ. Không ép mọi lượt phải gọi tool và không tự suy diễn dữ kiện thiếu.

Mỗi batch phải giữ assistant message chứa tool calls và một tool-result message tương ứng cho từng call ID, kể cả call lỗi/bị chặn. Không gửi tiếp hội thoại dang dở thiếu kết quả tool. Ban đầu thực thi tuần tự; chỉ song song hóa tool đọc độc lập sau khi kiểm chứng dependency và giới hạn.

## 4. Cấu trúc module đề xuất

```text
app/agent/
  contracts.py                 # giữ contract hiện có
  tool_calling/
    contracts.py               # ToolSpec, ToolInvocation, ToolResult, AgentTurnResult
    registry.py                # schema + mô tả + handler + execution policy
    model_client.py            # adapter provider, message/tool-call serialization
    context.py                 # lịch sử, memory, dữ kiện, entity đã hiển thị
    runtime.py                 # vòng lặp quyết định/thực thi/kết thúc
    tool_executor.py           # validate, timeout, error, quyền, idempotency
    evidence.py                # gom nguồn theo invocation và giới hạn context
    response.py                # verifier, repair, fallback có evidence
    compatibility.py           # adapter API/state/metrics/cards hiện có
    prompts.py                 # chỉ dẫn lựa chọn và dùng evidence
```

Giữ `app/tools/` làm implementation nghiệp vụ và dữ liệu. Không copy implementation từ `chat_cli_lab`; dùng lab như tài liệu tham khảo cho planner/evidence. Lab có cấu hình tắt tool ở live, nên không lấy luồng đó làm runtime production.

## 5. Contract tool và context

- Registry bắt đầu với các tool trong allowlist hiện có, đối chiếu từng chữ ký thật trước khi expose. Bổ sung tool khác chỉ khi có nhu cầu và implementation được kiểm chứng.
- Tách schema model được thấy khỏi tham số server inject. `session_id`, owner, store và execution context lấy từ server; LLM không được chọn phiên hoặc quyền.
- Sinh schema provider từ Pydantic và kiểm tra tương thích schema. Nếu bật strict mode, chuẩn hóa required/nullable/additionalProperties phù hợp và có test contract.
- Mô tả rõ tool giải quyết gì, đầu vào nào bắt buộc, kết quả nào không có; không dùng prompt để giả vờ tool hỗ trợ bộ lọc chưa triển khai.
- LLM có thể suy luận ngữ nghĩa câu hỏi; tên/ID xe phải đối chiếu catalog. Alias mơ hồ trả danh sách ứng viên hoặc yêu cầu hỏi lại, không tự gán xe cuối cùng.
- Context giữ câu người dùng nguyên bản, lịch sử giới hạn, tiêu chí mới/cũ, pending clarification và danh sách xe đã hiển thị theo thứ tự. Slot rule hiện có chỉ là gợi ý kèm nguồn, không ghi đè câu người dùng.
- Tham chiếu “mẫu thứ hai”, “xe này”, “rẻ hơn mẫu vừa nói” phải dựa vào danh sách hiển thị đã lưu; mơ hồ thì hỏi lại.
- ToolResult có `tool_call_id`, `tool_name`, `status`, dữ liệu, nguồn, lỗi có cấu trúc và thông tin thiếu. Phân biệt `empty`, `invalid_arguments`, `needs_clarification`, `unavailable`, `blocked`, `success`.
- ToolInvocation lưu tham số đã validate và trạng thái thực thi. Việc serialize dữ liệu ra log phải che dữ liệu cá nhân.
- `handoff_to_human` và `create_complaint_ticket` có policy riêng: kiểm tra ý định/yêu cầu người dùng theo nghiệp vụ hiện có, inject phiên server, chống tạo trùng bằng khóa bền vững. Không dựa vào một boolean do model tự khai.
- Các công cụ tính toán dùng phép tính trong code, giả định được cấu hình hoặc xác nhận rõ; thiếu đầu vào thì trả trạng thái thiếu dữ liệu.

## 6. Vòng lặp và cơ chế dừng

1. Nạp state và kiểm tra giới hạn trước model request.
2. Gửi messages cùng tool schemas; để model tự quyết định tool hoặc nội dung.
3. Nếu có tool calls: validate từng call, kiểm tra quyền và budget trước khi chạy. Tính giới hạn theo số invocation, không chỉ số vòng lặp.
4. Trả lỗi có cấu trúc cho model để sửa tham số hoặc hỏi người dùng. Không tự rơi về keyword router.
5. Append kết quả và gọi lại model nếu còn budget. Hỗ trợ gọi tool tiếp dựa trên kết quả bước trước.
6. Nếu model trả nội dung cuối: verify với evidence và yêu cầu gốc. Repair bị giới hạn và không được kích hoạt tool ghi.
7. Dừng khi hết budget, timeout tổng, gọi lặp không tiến triển hoặc đạt giới hạn repair; trả phần đã xác minh và điều còn thiếu.

Giữ `MAX_TOOL_STEPS` và giới hạn conversation hiện có; thêm giới hạn model rounds/turn, deadline/turn và kích thước tool output. Đếm cả request lỗi đã gửi provider; usage/chi phí không có phải ghi unknown, không giả là 0. Kiểm tra budget ngay trước từng request, bao gồm repair.

Dùng call ID để ghép message, không dùng nó làm khóa chống tác vụ ghi trùng giữa các retry. Tool đọc có thể cache trong turn theo tên + tham số chuẩn hóa; tool ghi cần khóa nghiệp vụ bền vững và kết quả đã lưu.

## 7. Kế hoạch triển khai theo bước

| Bước | Nội dung | Điều kiện hoàn tất |
|---|---|---|
| 1. Chốt baseline | Ghi nhận API/state/stream contract; chạy bộ test liên quan; kiểm kê tool và guardrail; tạo tập hội thoại chuẩn | Phân biệt test bảo vệ hành vi người dùng với test khóa cách triển khai cũ |
| 2. Registry và executor | Schema chung, handler wrappers, server context, lỗi, invocation/evidence theo call ID | Tool gọi trực tiếp qua executor có kết quả tương đương implementation hiện có; không bypass validation/quyền |
| 3. Model adapter và loop | Native tools, nhiều vòng, nhiều call, dừng/budget, timeout; mock provider | Test chứng minh model chọn tool và có thể đổi thứ tự/không gọi tool mà không phụ thuộc intent |
| 4. Memory và response | Bỏ chặn nghiệp vụ của `_intent/_gate` trên nhánh mới; verifier/repair; adapter output và metrics | Theo được hội thoại nối tiếp, nhiều ý, hỏi lại và nhiều lần cùng tool |
| 5. Tool ghi và persistence | Authorization context, user intent policy, idempotency, ownership, retry/restart | Không tạo ticket/handoff ngoài ý định hoặc tạo trùng khi retry |
| 6. Tích hợp và rollout | Feature flag legacy/native; API/stream cùng runtime; eval offline rồi live có kiểm soát | Đạt tiêu chí nghiệm thu, có trace thật và rollback đã thử |
| 7. Dọn legacy | Chuyển mặc định sau khi eval đạt; bỏ routing keyword/intent khỏi đường mới; cập nhật tài liệu/test | Không còn đường chọn tool theo keyword/intent trong runtime native |

Triển khai các bước theo dependency. Bước 1–4 ưu tiên tool đọc; chỉ bật tool ghi sau bước 5. Không cần viết lại frontend nếu adapter giữ hợp đồng API.

## 8. Kiểm thử và tiêu chí nghiệm thu

### Bộ kiểm thử bắt buộc

- Provider mock trả chuỗi tool calls → tool results → final: kiểm tra IDs, message role, tham số và evidence.
- Model chọn tool khác nhau với cùng metadata intent; vẫn thực thi đúng đề xuất hợp lệ. Chứng minh classifier không khóa tool.
- Một lượt có nhiều yêu cầu, tool phụ thuộc kết quả trước và cùng tool gọi hai xe khác nhau; không mất kết quả.
- Các ca thực tế: xe rẻ nhất; màu xe; chính sách pin; so sánh hai mẫu; hỏi showroom; trả góp; “mẫu thứ hai”; đổi ngân sách; câu thiếu model.
- Unknown tool, JSON hỏng, thừa field, ID xe không hợp lệ, tool timeout, output rỗng, provider từ chối hoặc trả nội dung không hợp lệ.
- Loop không tiến triển, hết model/tool budget trong batch, hết budget trước repair, tool output quá lớn.
- Prompt injection trong dữ liệu/RAG không được thay quyền hoặc gọi handler ngoài registry.
- Tác vụ ghi bị từ chối khi không đủ ý định/quyền; retry và restart không tạo trùng; không truy cập phiên khác.
- Giữ contract API, session ownership, persistence, card xe và progress streaming hiện có. Test UI progress phản ánh tool thực tế, không còn nhãn Jev cố định cho nhánh native.
- Evidence verifier chặn số liệu/xe/cam kết không có nguồn; câu chào/hỏi lại hợp lệ vẫn được trả lời.

### Cổng bật mặc định

1. Toàn bộ test contract, quyền, isolation, budget và idempotency phải đạt.
2. Trên tập ca bắt buộc đã chốt, chọn đúng tool hoặc hỏi lại đúng khi thiếu dữ kiện; kiểm tra cả arguments, thứ tự và đáp án cuối. Chấp nhận các kế hoạch tương đương hợp lệ.
3. Không có dữ kiện bịa hoặc tác vụ ghi trái quyền trong bộ nghiệm thu. Đây là tiêu chí bộ test, không phải cam kết tuyệt đối về model.
4. So sánh legacy/native trên cùng tập hội thoại với số lần gọi, token, chi phí và p50/p95 latency. Chốt ngưỡng trước khi chạy live; chưa có baseline thì không tự đặt số giả.
5. Kiểm chứng trực tiếp provider cấu hình thực tế hỗ trợ vòng tools và có ít nhất trace thật cho single-call, multi-call và follow-up. Mock không thay thế kiểm chứng live.

## 9. Rollout và rollback

Thêm cấu hình `AGENT_RUNTIME=legacy|native`; mặc định legacy trong lúc phát triển. Ghim runtime theo conversation để không đổi cấu trúc state giữa phiên; phiên mới dùng cấu hình mới. Thêm version cho state native, đọc được state cũ qua adapter và rollback không mất lịch sử hiển thị.

Native không tự fallback sang legacy để chọn tool khi lỗi provider. Trả thông báo hoặc phần evidence an toàn; quản trị có thể rollback cho phiên mới. Không chạy shadow có side effect; replay/eval chỉ dùng tool đọc hoặc stub tool ghi.

Trace theo request/session gồm runtime version, model, call ID, tool, trạng thái, duration, usage và nguyên nhân dừng; không ghi raw nội dung cá nhân mặc định. Báo cáo nghiệm thu phải phân biệt kết quả mock/offline với provider live.

## 10. Phạm vi bàn giao

- Runtime native tool calling và registry có kiểm tra quyền/tham số.
- Adapter giữ API/frontend và memory hoạt động.
- Test hành vi, tập eval, trace kiểm chứng và báo cáo so sánh baseline.
- Cấu hình bật/tắt, hướng dẫn rollback và tài liệu kiến trúc mới.
- Danh sách hạn chế của tool được ghi rõ; yêu cầu vượt năng lực trả thiếu dữ liệu hoặc hỏi lại, không giải quyết bằng thêm keyword route.
