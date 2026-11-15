Mình đã giải nén và review phần A gồm src/agent/scope/** và toàn bộ tests/agent_v2/scope/**. Kết luận hiện tại của mình là:
A: FIX BEFORE MERGE.
Kiến trúc và ownership nhìn chung đúng, nhưng có 2 vấn đề cần sửa trước merge, cộng thêm vài điểm nên xác nhận khi mình đối chiếu với D.

Đánh giá nhanh
| Hạng mục A | Đánh giá | Nhận xét |
|---|---|---|
| Ownership | ✅ | Chỉ đụng `scope/**` + tests, không lấn B/C/D |
| Public API `classify_scope()` | ✅ | Đúng contract |
| Entity resolver từ Data v4 | ✅ | Khá tốt, typo conservative, không tự nâng VF11/Honda thành supported |
| Multi-turn/context | ✅ | `"không"`, `"con thứ hai"`, `"xe kia"` đã được xử lý khá cẩn thận |
| Premise detection | ✅ | Không tự sửa fact, chỉ gắn flag |
| Query classification | ❌ **Blocker** | Từ `chạy` đang bị hiểu thành `SAFETY` |
| Semantic Luna fallback | ⚠️ **Khả năng blocker A↔D** | A đang gọi gateway theo interface kiểu LangChain cũ |
| Competitor/unsupported tổng quát | ⚠️ | Hiện hardcode khá ít brand/pattern |
| Full A test suite | ❌ **Chưa đủ điều kiện merge** | A chỉ xác nhận `38 passed`; 110 tests mới chỉ collect, full suite chưa green |
| Compile Python | ✅ | Mình chạy `compileall`, pass |


1. Lỗi quan trọng nhất: "chạy" đang bị coi là safety
Trong semantic_classifier.py, A có:
_SAFETY = re.compile(    r"\b(an toan|chay|nong|ngap|ro dien|chap dien|va cham|tui khi|phanh)\b")


Nhưng text được bỏ dấu trước khi classify:
"chạy" → "chay"
"cháy" → "chay"

Thế nên hai nghĩa hoàn toàn khác nhau bị nhập làm một.
Mình kiểm tra trực tiếp:
"Kyo chạy 500 km đúng không?"
→ normalize: "kyo chay 500 km dung khong?"
→ SAFETY = True

"Kyo chạy được bao xa?"
→ SAFETY = True

Điều này rất nguy hiểm vì case P0:
Kyo chạy 500 km đúng không?

đáng ra phải đi:
VEHICLE_FACT
→ STRUCTURED evidence
→ kiểm range
→ sửa false premise

nhưng A có khả năng route thành:
SAFETY
→ COMMON_RAG / VEHICLE_RAG / POLICY

Sai route từ đầu.
Tương tự, regex còn có:
phanh

nên câu:
"Kyo có phanh ABS không?"

có nguy cơ thành SAFETY, trong khi thực chất đây là VEHICLE_FACT / feature.
Cái này cần A sửa trước merge.
Ít nhất phải thêm regression tests:
assert classify_query("Kyo chạy 500 km đúng không?") == QueryClass.VEHICLE_FACTassert classify_query("Kyo chạy được bao xa?") == QueryClass.VEHICLE_FACTassert classify_query("Kyo có phanh ABS không?") == QueryClass.VEHICLE_FACTassert classify_query("Pin xe bị cháy có nguy hiểm không?") == QueryClass.SAFETY


Tức phải phân biệt “chạy xe” và “cháy pin” theo phrase/context, không dựa vào một token chay.


2. A đang có khả năng không khớp LLM gateway của D
A hiện gọi:
get_runtime_llm()    .with_structured_output(_SemanticQueryResult)    .ainvoke(...)


Đây là shape rất giống abstraction ChatOpenAI/LangChain.
Nhưng D của bạn đã chuyển runtime sang:
openai.AsyncOpenAI
Responses API

và đã bỏ direct dependencies langchain / langchain-openai; gateway D hỗ trợ text + Pydantic structured invocation trực tiếp.    d_runtime_implementation_report
Vì vậy đây là integration red flag rất lớn.
Đáng ngại hơn là A đang:
except Exception:    return None


nên nếu gateway API không khớp, Agent không crash mà semantic fallback sẽ âm thầm biến thành:
NEED_CLARIFICATION

Tức integration test có thể tưởng hệ thống “an toàn”, nhưng thực ra semantic reasoning của A đã chết.
Mình chưa kết luận 100% cho đến khi bạn gửi source D thực tế cho mình đối chiếu, nhưng khả năng cao A phải chuyển sang public structured-invocation API của gateway D, chứ không gọi .with_structured_output(...).ainvoke(...).
Đây là chỗ mình sẽ kiểm lại chính xác khi review D.


3. RISKY cho mọi common safety question cần kiểm với D
Trong service.py:
Answerability.RISKYif query_class.value == "safety"


Nghĩa là:
"Có xe nào chống cháy không?"

sẽ ra:
COMMON_DOMAIN
SAFETY
RISKY

Cái này chưa chắc sai, phụ thuộc D route RISKY như thế nào.
Nếu D hiểu:
RISKY → safe/handoff

thì sai mục tiêu, bởi các câu safety thông tin thông thường phải được:
B lấy safety evidence
→ C sửa premise + trả lời grounded

chứ không phải từ chối/handoff.
Nếu D vẫn cho RISKY vào evidence path thì không sao.
Vì vậy chưa bắt A sửa điểm này, mình sẽ đánh dấu để khi bạn gửi D source, mình đối chiếu graph routing.


4. Unsupported competitor hiện chưa đủ tổng quát
A đang hardcode:
VF<number>HondaYamahaVespaPiaggioDat BikeSelex


Mentor case:
VF11
Honda Vision

thì pass.
Nhưng nếu evaluator hỏi:
Yadea ...
Pega ...
VF e34 ...

thì không chắc được nhận thành UNSUPPORTED_ENTITY.
Đặc biệt:
VF e34

không match regex:
vf\s*\d+

vì có chữ e trước 34.
Đây là quality gap A nên cải thiện trước final D9, nhưng mình không xếp nặng bằng lỗi "chạy" → SAFETY.
A cần bảo đảm principle:
named vehicle/product
+
không resolve vào Data v4 catalog
→ không được tự coi như supported/common fact target

Không nhất thiết phải tạo một danh sách competitor khổng lồ.
5. Full test suite của A chưa thực sự pass
Handoff của A ghi rất rõ:
38 A8 cases passed
110 tests collected
full scope suite NOT VERIFIED

và bản thân A nói suite dừng tiến triển khi sang async tests.
Với cách merge an toàn mà chúng ta đã thống nhất thì không nên merge branch A khi owner chưa chứng minh full module suite green.
Mình muốn sau khi sửa hai vấn đề trên A chạy:
pytest tests/agent_v2/scope -q

và phải có một kết quả cuối cùng kiểu:
110 passed

hoặc số mới lớn hơn nếu thêm regression tests.
Không chấp nhận:
110 collected

thay cho:
110 passed

6. Một chi tiết nhỏ về handoff
Bạn nói zip này chỉ chứa file A đã sửa. Trong zip có:
src/agent/scope/rules.py
src/agent/scope/__init__.py

nhưng HANDOFF.md không liệt kê hai file này trong “Files changed”.
Không ảnh hưởng architecture, nhưng sau này nên yêu cầu handoff liệt kê đúng git diff --name-only để integrator không bỏ sót file.
Kết luận A hiện tại
Mình chốt:
Ownership                     PASS
Contract classify_scope       PASS
Entity resolution             PASS
Context/multi-turn            PASS
Premise detection             PASS

"chạy" vs "cháy" routing      FAIL — sửa trước merge
A ↔ D semantic gateway        NEED VERIFY / likely mismatch
Full 110-test suite           NOT VERIFIED
Unsupported generic entity    IMPROVE before final acceptance

Chưa merge A vào branch D lúc này.

Bạn có thể gửi A nguyên nội dung ngắn này:

Review integration phát hiện 2 việc cần xử lý trước merge:
1. Query classifier đang normalize cả “chạy” và “cháy” thành chay, trong khi _SAFETY match token chay. Vì vậy các câu như Kyo chạy 500 km đúng không? hoặc Kyo chạy được bao xa? có thể bị classify thành SAFETY thay vì VEHICLE_FACT. Hãy sửa safety detection theo phrase/context và thêm regression tests cho:
Kyo chạy 500 km đúng không? -> VEHICLE_FACT
Kyo chạy được bao xa? -> VEHICLE_FACT
Kyo có phanh ABS không? -> VEHICLE_FACT
Pin xe bị cháy có nguy hiểm không? -> SAFETY

2. Semantic fallback hiện gọi get_runtime_llm().with_structured_output(...).ainvoke(...). D runtime đã chuyển sang direct OpenAI SDK gateway. Chưa tự sửa contract, nhưng hãy chuẩn bị align semantic classifier với public structured-invocation interface của D sau khi integrator xác nhận exact gateway API. Không giữ dependency vào LangChain-shaped interface nếu D gateway không expose nó.
Sau đó chạy lại toàn bộ:
pytest tests/agent_v2/scope -q

và gửi kết quả pass thực tế, không chỉ --collect-only.
Không sửa B/C/D/contracts/Data v4.