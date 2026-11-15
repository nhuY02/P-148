# Mục 1 — đồng bộ ngữ cảnh xe

Ngày: 2026-10-12. Chỉ hoàn thành mục 1 trong chuỗi sửa đã thống nhất.

## Lỗi và nguyên nhân

Xe người dùng nêu trước đây chỉ được cập nhật sau khi chọn chứng cứ thành công. Khi câu “tôi muốn mua Evo” lỗi, câu nối “giá” thiếu phạm vi xe cho validator, dù planner có thể chọn đúng Evo. Writer kiểm canonical theo câu gốc cũng có thể coi tên Evo là thông tin mới.

## Cách xử lý

- `turn_context.py` xác định xe của lượt hiện tại trước lời gọi provider. Tên xe rõ ràng được giữ ngay cả khi chọn chứng cứ lỗi; đổi tên xe cập nhật phạm vi mới.
- Giữ `raw_question`; tạo `resolved_question` như “Evo: giá” cho câu nối có ngữ cảnh hợp lệ. Jev và source planner nhận câu gốc cùng phạm vi phiên; FAQ, writer và kiểm canonical dùng cùng câu đã xác định phạm vi.
- Câu toàn catalog không kế thừa riêng Evo. Chuyển sang xe chưa biết hoặc so sánh có xe chưa biết không âm thầm dùng xe cũ cho câu nối mơ hồ.
- FAQ lưu câu có tên xe, không tạo alias toàn cục chỉ là “giá”. Ref tool kế thừa xe ghi origin=session, khác với tên xe có trong câu nhập.
- Trace và JSON phiên giữ cả câu gốc, câu đã xác định phạm vi và nguồn xác định xe. Bộ kiểm writer về xe/số liệu vẫn giữ nguyên.

File runtime: `turn_context.py` (mới), `logic.py`, `tool_answers.py`, `providers.py`. Test: `tests/test_vehicle_context.py`, harness `tests/run_live_vehicle_context.py`. Serializer phiên hiện có đã ghi context_resolution nên không cần sửa serializer.

## Test và tự rà

Baseline source_answers 14/14, natural_writer 31/31. Regression đầu 7 test có 2 failures và 1 error: mất xe sau lỗi, mất xe khi đổi xe và thiếu context trace. Output đỏ được quan sát trong phiên; không dựng lại artifact cho output chưa lưu.

Lượt suite đầu 469 test còn một failure ở câu nối “đi tới đâu vậy”. Bổ sung nhận diện câu nối quãng đường đang được hỗ trợ. Tự rà thêm câu “thế còn giá”, câu rỗng, xe chưa biết, câu giá ngoài domain, so sánh chưa đủ xe, đổi số liệu trong canonical và JSON phiên.

Test cache ban đầu kỳ vọng không gọi provider với alias, nhưng exact_question hiện không tra alias và provider giả không chọn FAQ. Sửa test để kiểm replay khi Jev chọn đúng FAQ và không gọi thêm planner/writer; không sửa gate alias thuộc mục 4.

| Test cuối | Kết quả |
| --- | --- |
| Regression ngữ cảnh | 15/15 |
| Suite chung | 477/477 |
| Acceptance | 62/62 |

Tất cả 0 failures/errors/skips. Artifacts: [summary](vehicle_context_checks/summary.json), [test riêng](vehicle_context_checks/targeted_final.txt), [suite chung](vehicle_context_checks/tests_final.txt), [acceptance](vehicle_context_checks/acceptance_final.txt).

## Live và giới hạn

Harness dùng câu tổng hợp, catalog công khai và FAQ RAM. Chuỗi mở đầu cố tình lỗi bằng provider giả; câu nối gọi Jev/Vilao thật tại hai API đã được phép. Không nạp FAQ thật/lịch sử thật, không ghi phiên hoặc sửa FAQ bền vững.

| Ca | Câu nối live | Kết quả |
| --- | --- | --- |
| CTX-01: mua Evo lỗi | giá | Evo đúng phạm vi; source_lookup; writer validated |
| CTX-02: Evo rồi đổi Viper lỗi | giá | Viper đúng phạm vi; source_lookup; writer validated |
| CTX-03: mua Evo lỗi | xe nào rẻ nhất | Không giới hạn riêng Evo; source_lookup; writer validated |
| CTX-04: Evo rồi Honda chưa có | giá | Không lấy Evo thay thế; còn source error “answer without evidence” |

Phạm vi đúng 4/4; writer chấp nhận 3/3 đáp án có chứng cứ. Jev 4 calls, Vilao 12 calls (plan_sources/compose_grounded/verify_rewrite mỗi loại 4). [Log live](live_vehicle_context.md), [JSONL từng ca](live_vehicle_context.jsonl).

Live thực hiện trước các bổ sung nhỏ cuối về câu nối đại từ/câu rỗng; test offline cuối bao phủ các bổ sung đó. Đây là bộ ca nhỏ, không chứng minh mọi cách diễn đạt đều được hiểu. Grammar xác định tham chiếu hữu hạn, không lọc evidence hay hardcode đáp án theo xe.

## Còn lại và bước tiếp theo

Mục 2: phục hồi lỗi chọn ID chứng cứ và ghi nguyên nhân rõ hơn, gồm lỗi còn lại CTX-04. Mục 3: giảm payload khoảng 75k token với kiểm coverage. Mục 4: gate FAQ/trace và trùng mục FAQ. Chưa triển khai các mục này. Không thay Data v4, .env, FAQ thật, parse.py, natural_writer.py hoặc verified_cache.py trong mục 1.
