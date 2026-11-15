# 18 — AI trả lời từ Data và kết quả tool

**Trạng thái:** Đã triển khai runtime; kiểm offline32test riêng,315tests chung và62acceptance đạt. Providers giả lập; chưa live18.
**Yêu cầu:** người dùng ngày2026-10-11 xác nhận tạo tài liệu trước, gồm so sánh xe, chi phí điện–xăng và trả góp.
**Phụ thuộc:** pipeline01–16 hiện hành, feedback/FAQ lifecycle mới và kiểm kê tool thực tế. Phần17 chưa triển khai;18 không được tự dọn runtime17, nhưng phải ghi adapter còn cần cho compatibility nếu triển khai18 trước17.

**Chi tiết:** [task](../task/18_data_and_tool_answers.md) · [log](../description/18_data_and_tool_answers.md).

## Mục tiêu

AI hiểu câu hỏi/ngữ cảnh, lập kế hoạch truy xuất Data và gọi tool phù hợp; code thực hiện phép tính. AI viết lời đáp từ chứng cứ nguồn và kết quả tool đã kiểm, giữ nguyên số, điều kiện, nguồn, giả định và giới hạn. Không thay việc gọi tool bằng đưa link tới trang tính.

Khi thiếu dữ liệu một bên so sánh, vẫn giữ và trả thông tin có nguồn của bên còn lại. Nếu đủ đầu vào cho kịch bản xe xăng tham chiếu thì có thể tính chi phí năng lượng; phải nói rõ đây không phải thông số của hãng/mẫu đang thiếu.

## Phạm vi

1. So sánh thông số/giá/cấu hình xe có dữ liệu: `src/tools/vehicle_compare.py` → `src/tools/catalog.py::compare_vehicles`.
2. Ước tính chi phí năng lượng điện–xăng: `src/tools/cost_calculator.py::calculate_operating_cost`.
3. Mô phỏng trả góp: `src/tools/installment_calculator.py::calculate_installment`.
4. Adapter Data v4, registry cho ba tool, planner tool requests, validation/execution, evidence, writer, trace/JSON và kiểm hồi quy.

Store locator, lead/handoff, ghi dữ liệu kinh doanh, sửa giao diện, mở trang web tự động và thu thập giá trực tuyến chưa thuộc18. Data v4 giữ chỉ đọc.

## Hiện trạng đã kiểm tra bằng đọc code

| Thành phần | Hiện trạng | Việc cần giải quyết |
| --- | --- | --- |
| Tool so sánh | `vehicle_compare.py` chỉ re-export; hàm thực ở catalog.py, dùng vehicle_evidence | Import `src.services.evidence` nhưng checkout hiện không có `src/services`; phải xử lý dependency/schema trước gọi |
| Tool chi phí | Có công thức, input validation, assumptions/warnings, monthly energy scope | Import VehicleDataRepository từ module thiếu; cần adapter dữ liệu cho schema đang có |
| Tool trả góp | Công thức niên kim, lãi0 được hỗ trợ, không xét duyệt tín dụng | Nhận giá/trả trước/kỳ hạn/lãi suất tường minh; không tự suy lãi hợp đồng |
| Endpoint compare | `/vehicles/compare` trả các bản ghi xe | Chưa gọi tool tạo chênh lệch; không đồng nhất API này với phép so sánh đã tính |
| Trang web | Có route compare/cost/installment; frontend có calculator và proposed-api | Sự tồn tại route/URL đề xuất chưa chứng minh tích hợp backend đang chạy |
| Data năng lượng | Có `data_v4/structured/energy_profiles.json`, key `profiles`, source_ids/is_estimate | DataSource lab hiện chưa đọc/fingerprint file này; tool cũ kỳ vọng dữ liệu `ev_energy_profiles` và metadata khác |
| Giá điện/xăng | Checkout không có thư mục `data/` hoặc `data_v4/operational/` | Chưa xác minh được bộ giá dùng mặc định của tool; không tạo giá hiện hành để lấp thiếu |

Các nhận xét trên là kiểm tra tĩnh. Chưa import/chạy tool, chưa xác minh endpoint/frontend hoạt động.

## Contract đề xuất

ToolRequest gồm request_id, tool_name thuộc registry, arguments có kiểu/đơn vị, input_refs và liên kết tới question_unit. AI chỉ đề xuất; code kiểm entity, vai trò tiền, cấu hình, nguồn, điều kiện và tham số trước thực thi.

ToolResult gồm request_id, tool_name, tool_version, status (`ok/partial/needs_info/no_evidence/error`), inputs_used, input_provenance, outputs, assumptions, warnings, missing, source_refs, data_fingerprint và calculation_scope. Trường estimate/approval theo tool phải được giữ. Tool lỗi không được thành output=0; kết quả có giả định không trở thành fact sản phẩm.

EvidenceBundle mở rộng hoặc bundle liên kết chứa catalog_facts, derived_facts có formula/tool reference, assumption_refs, missing/warnings. Schema và version phải được chốt trước code; validator không được nhầm derived fact với nguồn công bố.

## Hành vi bắt buộc

- Không xóa entity đã biết chỉ vì có một entity chưa rõ/ngoài catalog. Giữ known_entities và unresolved_mentions riêng; không dùng xe phiên trước thay cho bên chưa biết.
- “So sánh Evo và Honda”: giữ Evo; ghi Honda chưa có mẫu/dữ liệu phù hợp. Trả phần Evo có nguồn. Chỉ tính kịch bản xe xăng tham chiếu nếu có profile năng lượng Evo và đủ giá/đầu vào; không tự chọn Honda Vision/Wave hay gắn giả định xe xăng thành dữ liệu Honda.
- Không tự gọi cost tool khi người dùng chỉ hỏi so sánh thông số; AI xác định phần yêu cầu cần tính chi phí. Có thể trình bày rõ tùy chọn/kịch bản tham chiếu, không lén thay ý hỏi.
- Dùng đầu vào người dùng đã cung cấp và ngữ cảnh có vai trò rõ. Không tự đặt daily_km, giá điện/xăng, lãi suất hay cấu hình. Chỉ dùng mặc định tham chiếu đã có cấu hình công khai và ghi nhãn; nếu không có, trả phần tính được/thiếu gì. Không hỏi feedback mẫu; chỉ yêu cầu đầu vào thực sự không thể thiếu nếu chưa có kịch bản hợp lệ.
- Giá snapshot quá hạn phải giữ warning/ngày nguồn và gọi là kịch bản theo snapshot, không gọi giá hiện hành. Nếu chưa có dữ liệu giá, tool không chạy phép tính tiền; có thể trả tiêu thụ ước tính nếu đủ chứng cứ cho phần đó.
- Tính chi phí năng lượng theo quãng đường/cấu hình nhất quán; kết quả tiết kiệm có thể âm. Không gọi kết quả năng lượng là tổng chi phí sở hữu; không coi phí thiếu dữ liệu là0.
- Trả góp dùng giá xe có nguồn hoặc đầu vào người dùng ghi rõ; tiền trả trước/thu nhập/ngân sách không tráo vai trò. Lãi suất là điều khoản có nguồn hoặc giả định mô phỏng tường minh. Giữ nhãn chưa xét duyệt, chưa gồm phí/bảo hiểm, cần xác nhận nhà cung cấp. Không diễn đạt mô phỏng thành ưu đãi hay cam kết vay.
- Review output sai status/ID phải được xử lý bằng validation/repair có giới hạn và log nguyên nhân. Không che thiếu dữ liệu Honda bằng thông báo API chung khi còn có chứng cứ Evo.
- Writer hiện chỉ chép text từ bundle: cần thiết kế parts chứa kết quả tool và disclosure có nguồn/refs, giữ gate số/đơn vị/điều kiện; không nới validator để model tự viết số.
- Kết quả tool theo quãng đường, giá, cấu hình hay khoản vay nằm trong phiên/JSON và tính lại khi đầu vào đổi. Không lưu kết quả cá nhân hoặc giả định tính toán thành FAQ tĩnh. FAQ công khai vẫn theo gate/lifecycle hiện hành; cache tool nếu đề xuất phải có key đủ tham số/version/fingerprint và không dùng chung FAQ.

## Hoàn thành khi triển khai

- Ba tool được registry gọi thật qua adapter; input/output phù hợp Data v4; dependency missing không bị che bằng mock/shim production.
- Trace từng lượt có kế hoạch, đầu vào, provenance, tool result/error, assumptions, review/writer acceptance và source refs; không chứa khóa/API credentials.
- Có test đúng/sai/biên, thay đầu vào trong phiên, hai bên so sánh đủ/thiếu, bảo toàn bên biết, estimate âm, source/profile sai cấu hình, nguồn đổi/quá hạn, lỗi tool và writer tự bịa.
- Test riêng18 đạt; kiểm chung các gate planner/executor/writer/FAQ/session bị ảnh hưởng đạt. Kiểm API live chỉ khi có payload/phạm vi được phép, tách rõ giả lập và model thật.
- Nhật ký có test đầu, đối chiếu, tự phản biện, sửa/test cuối và các giới hạn thực tế. Không ghi đã hoàn thành18 từ việc chỉ tạo tài liệu.
