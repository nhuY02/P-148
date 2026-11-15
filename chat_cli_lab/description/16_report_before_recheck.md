# Đánh giá phần 16 — 2026-10-11 (Asia/Bangkok)

**Quyết định: CHƯA ĐẠT cổng chuyển runtime; không sang phần 17.**

## Kết quả thực đo

| Nhóm | Kết quả | Giới hạn |
|---|---|---|
| Test gốc | 208 test; 50 failure records, 4 errors | Có subtest; không suy số pass bằng phép trừ đơn giản |
| Acceptance | 62 test; 3 failures | Ba invariant cache offline thuộc contract cũ |
| Baseline Task02 offline | 14/15 | FAQ repeat offline không còn ghi FAQ mới |
| Holdout giữ từ Task02 | 4/4 | Nhãn tự soạn trước đó; không phải đánh giá độc lập từ người khác |
| Tập tự soạn16 | 8/8 | Lần đầu6/8; sau dùng tìm lỗi là regression, không còn unseen holdout |
| Live baseline công khai | 5/5 ca, 7 lượt | Chỉ proxy checks của fixture; không phải accuracy tổng quát |

## Live lượt cuối

API thành công 17/17: Jev 7, planner 5, writer 5. Writer applied 4/5; một fallback vẫn có thể đạt yêu cầu câu hỏi vì dùng chứng cứ code.
Độ trễ cả ChatLab.answer(): p50 4.732s; p95 nearest-rank 9.110s trên 7 lượt. Bao gồm API, không gồm tải DataSource. FAQ hit bỏ planner/writer. Không đặt SLA tiền/tốc độ từ mẫu nhỏ khi chưa có ngân sách người dùng.

| Thành phần | Usage thật API trả |
|---|---|
| jev | {"input_tokens": 3973, "output_tokens": 371, "cost": 0.000166866} |
| planner | {"prompt_tokens": 6415, "completion_tokens": 454, "total_tokens": 6869} |
| writer | {"prompt_tokens": 2688, "completion_tokens": 275, "total_tokens": 2963} |

Chi phí invoice tổng: chưa biết. Chỉ Jev có usage.cost trong mẫu; không gán USD nếu response không nêu currency, không suy chi phí writer/planner bằng 0. API retry/model/provider có thể khác môi trường sản xuất.

## So baseline và sửa lỗi

BASELINE_REPORT hiện tại Task02 đã đo15/15 offline (median0.472ms). Nay14/15 vì hợp đồng14/15 chủ ý không tạo FAQ offline/schema1; ca này được kiểm trên pipeline mới bằng controlled provider và live, sau sửa live đã hit. Lượt baseline đầu Task02 ghi5/15 trong description02 là mốc lịch sử khác, không thay báo cáo gốc. Không so latency offline với API như cùng workload.

- Parser VND: số tiền dạng 800000 đồng chưa đọc, fuzzy đổi đồng thành đường. Bổ sung số VND nguyên/thousands và bảo vệ đơn vị tiền; regression kiểm vai trò tiền/kỳ hạn không thành ngân sách.
- Tốc độ cực đại chưa được map attribute; mở synonym chung cho tốc độ/vận tốc tối đa/cực đại, không quy tắc riêng xe/case.
- Jev chọn FAQ c0 với confidence0.72 nhưng ngưỡng0.8 làm miss. Sau baseline thực, thêm ngưỡng verified FAQ0.7 chỉ khi code_equivalent=true; gate schema2/nguồn/TTL/condition/replay vẫn bắt buộc. Ngưỡng unverified0.8 giữ; model vẫn phải chọn. Hiệu chỉnh trên mẫu nhỏ, không coi đã calibration tổng quát.
- Instrumentation ban đầu gọi nhầm planner là writer do so tên trong prompt; sửa phân loại theo vai trò đầu system prompt và chạy lại live. Số gọi17 ở lượt cuối được phân loại đúng7/5/5.

## Chưa đạt và bước tiếp theo

Giữ toàn bộ failure/error gốc ở 16_tests_final.json/txt và acceptance tương ứng. Nhóm đỏ: fixture schema1/candidate legacy, cache offline được bỏ ở14/15, adapter chỉ compose thay compose_grounded, expectation pending trước13, wording guard cũ, helper13 đòi FAQ=0 trước14; một số assertion cần đối chiếu riêng về budget/profile/routing. Không sửa expected chỉ để xanh, không bỏ test, không tuyên bố các failure đều vô hại.
Cần nâng fixture/schema/adapter có chứng cứ đúng và rà từng assertion theo contract hiện tại, sau đó chạy lại toàn suite trước khi dọn runtime17. Lần này đã sửa lỗi runtime thật đo được và đo lại; cổng test toàn bộ vẫn đỏ nên phần16 chưa đạt quyết định chuyển runtime.

## Dữ liệu và phạm vi

FAQ thật SHA256 cca7e17a8e9bf7a862567216839fdd606c34105c430dd03ca8762ccefbe0b0bc không đổi so phần15. Data fingerprint 63011b59b19f5da6cc681364b0e2bd4919d28a99b37f2ceba7a4f9caa27d3b5a khớp baseline. Mọi ca chạy FAQ :memory:, test filesystem dùng SQLite tạm; không sửa Data v4/.env/FAQ thật, không branch/commit/push.
User đã cho phép writer payload frame/bundle với baseline công khai; không gửi tập tiền/thu nhập tự soạn lên API. Tập tự soạn mới có nhãn trước đo, file evaluation_cases16.json; after-fix chỉ là regression. Tập held-out4 từ02 không dùng để viết sửa rule. Không có bộ holdout do bên ngoài cung cấp.

Artifacts JSON ghi query/frame/fact/source/route/output/call/usage/latency, không khóa API. 16_live_network_blocked.json là lượt sandbox API lỗi, không tính thành công. Một diagnostic fullsuite thiếu TEMP gây PermissionError riêng, không dùng làm kết quả cuối.
