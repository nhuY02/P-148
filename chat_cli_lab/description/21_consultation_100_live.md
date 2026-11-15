# Nhật ký 21 — 100 câu tư vấn xe live (2026-10-14)

## Phạm vi và cách chấm

- Bộ câu hỏi/đáp án kỳ vọng: `benchmark/consultation_100_cases.json` và bản đọc `benchmark/consultation_100_qa.md`. Mỗi câu có nguồn hoặc đánh dấu điều kiện/thiếu chứng cứ. Đáp án kỳ vọng chỉ nằm trong benchmark; runner chỉ gửi `question` vào `Runtime.full_without_faq`, không gửi `expected_answer` hay ID ca vào runtime/prompt.
- Cả hai lượt đều gọi Jev → chọn dữ liệu → Writer nếu đủ chứng cứ, bỏ FAQ trong trang thử. Mỗi câu có trạng thái phiên mới. Log là kết quả thật từ API đã cấu hình; không có đáp án do người viết điền vào log.
- Rà thủ công theo nghĩa: **đạt** khi trả lời đúng yêu cầu và điều kiện nguồn; **một phần** khi thông tin an toàn/có ích nhưng thiếu ý chính hoặc trình bày dài; **chưa đạt** khi sai thuộc tính, không trả lời dù data có, hoặc đưa nhầm cấu hình. Đây là rà nội bộ, chưa phải chấm mù độc lập; không coi `route=source_lookup` là đúng tự động.

## Kết quả live

| Lượt | Log | Số câu / lỗi chạy | Chọn nguồn bằng AI | Prompt tokens của bước chọn nguồn | Thời gian cộng dồn |
|---|---|---:|---:|---:|---:|
| Trước sửa | `benchmark/consultation_100_live_20261014.jsonl` | 100 / 0 | 153 calls | 1.649.876 | 921,5 giây |
| Sau loạt sửa chính | `benchmark/consultation_100_final_20261014.jsonl` | 100 / 0 | 76 calls, 4 repair | 1.171.445 | 750,12 giây |

Ở lượt hai, route gồm 44 `source_lookup`, 20 `related_only`, 14 `tool_answer`, 10 `needs_official_channel`, 7 `uncertain`, 4 `none`, 1 `clarify`. Writer gọi 74 lần, bản viết lại được áp dụng 44 lần. Đây là usage API trả về cho bước chọn nguồn, không phải tổng hóa đơn hay giá tiền. Số call/token/thời gian của hai lượt chịu biến động API và khác snapshot mã, nên không dùng làm cam kết hiệu năng.

Rà thủ công lượt hai trước những sửa cuối: **58 đạt, 27 một phần, 15 chưa đạt**. Các ca chưa đạt: `006,007,010,015,017,018,020,023,029,030,041,051,065,087,089`. Các ca một phần: `008,016,024,028,035,036,037,040,048,053,054,056,059,062,064,066,068,069,070,074,080,083,084,085,086,088,099`. Các ID còn lại được rà là đạt theo rubric trên. Điểm này mô tả **snapshot lượt hai**, không được gọi là độ chính xác của mã cuối vì có thêm sửa sau khi tiến trình chạy. Một số ca thiếu dữ liệu và thiếu tích hợp vẫn phải chấp nhận trả lời có điều kiện thay vì bịa số.

## Nguyên nhân và sửa theo quy tắc chung

1. **Chọn nhầm hoặc không thấy fact có sẵn:** mở thêm fact có nguồn về màu, bằng lái, lắp/tháo pin, đổi pin, chính sách thuê; tra structured fact theo `entity + field + conditions`. Thêm shortlist từ toàn catalog cho thuộc tính số và feature supported. Ca `006,007,010,018,023,029,030,041` hỏi lại đã trả được thuộc tính có nguồn; `023` được hỏi lại lần nữa sau sửa nhận diện “cốp to”.
2. **Trộn cấu hình hoặc loại giá:** giới hạn match theo số pin, loại giá kèm/chưa kèm pin; tính chênh lệch/budget bằng giá catalog có nguồn. Ca `035` xác định 35 triệu Viper là chưa gồm pin; `036` phân biệt giá catalog với giá lăn bánh; `053` giữ hai cấu hình Viper; `054` không nhân đôi 1 pin để đoán 2 pin.
3. **Câu nhu cầu cần suy luận số:** so nhu cầu km/tải trọng với fact đúng cấu hình, giữ điều kiện “công bố không bảo đảm thực tế” và tính tổng người/hàng. Nếu Writer bác bản viết lại, giữ các mục đã tính từ fact thay vì xóa đáp án. Ca `022,027,043` đã thể hiện so số đúng; `041` sau sửa trả lời 50 km/ngày nhưng không cam kết không sạc giữa đường.
   Sau lượt 100, thêm lọc tầm hoạt động theo ngưỡng và đúng số pin từ catalog: `015` hỏi lại đã nêu các mẫu 134 km/1 pin có nguồn, không suy quãng đường thực tế.
4. **Câu trả góp/chi phí:** trang thử bật công cụ tính theo input có thật, đổi tên trường thiếu sang tiếng Việt. Khi thiếu lãi suất, giá điện, mức tiêu hao xe xăng, không tạo con số. Câu `070` hỏi lại không còn in tên biến kỹ thuật.
   Với yêu cầu hỏi tiền gốc còn lại sau trả trước, code trừ giá mua kèm pin đã xác minh theo đúng mẫu; `087` hỏi lại cho Feliz 2025: 26 triệu trừ 10 triệu = 16 triệu tiền gốc, chưa gồm lãi/phí.
5. **Đặt cọc/showroom/tồn kho:** thiếu công cụ giao dịch, vị trí và tồn kho trong Data v4 nên nói rõ giới hạn và dẫn trang sản phẩm đúng mẫu nếu có. Không tạo giao dịch hoặc cửa hàng giả.

## Kiểm không fix cứng

- Tìm trong các module runtime `logic.py`, `parse.py`, `source_answers.py`, `source_context.py`, `natural_writer.py`: không có đường đọc bộ `consultation_100_cases.json` hay `expected_answer`. Quy tắc dùng trường dữ liệu, điều kiện pin, giá, số km, nguồn và input người dùng; không gán đáp án theo ID/câu hỏi mẫu.
- Ngoài 100 câu, hỏi live 5 câu diễn đạt mới: “Xe nào có cốp to nhất để mang cặp đi học?” → 35/17/14 lít có nguồn và lưu ý kích thước thực; “Evo giá 18,8 triệu đã có pin chưa?” → xác định chưa pin, giá kèm pin 24,1 triệu; “Xe nào có USB, không quá 30 triệu?” → 3 ứng viên có feature/giá đúng nguồn; “Flazz Max 12,5 triệu đã gồm pin và phí ra biển chưa?” → phân biệt giá chưa pin và thiếu phí địa phương. Câu diễn đạt “Amio S2 lắp 2 pin thì chạy được khoảng bao nhiêu km?” ban đầu trả `uncertain` với số 1 pin; sửa nhận diện ý hỏi quãng đường chung và hỏi lại live → `no_evidence` cho cấu hình 2 pin. Không thêm câu này vào bảng đáp án runtime.
- Hỏi lại 14 ca bị ảnh hưởng rồi thêm `015,087` trong `benchmark/consultation_100_last_recheck_20261014.jsonl`; ca `023` và `087` xuất hiện hai dòng vì mỗi ca được hỏi trước và sau một sửa nhỏ. Log này là recheck chọn lọc, không thay thế lượt 100 câu.

## Vấn đề còn tồn tại

- `017` hỏi **đèn sáng nhất** bị hỏi lại intent; Data v4 không có phép đo độ sáng đồng chuẩn, nên cần trả đúng “chưa có chứng cứ xếp hạng”. `020` hỏi đánh đổi giá/pin, `051` hỏi công bố so với thực tế vẫn trả thiếu dữ liệu quá chung.
- `065` kWh/100 km chưa dùng được hồ sơ năng lượng để ước tính đúng điều kiện. `089` lãi suất hiện tại nên nói thẳng Data v4 không có chương trình/lãi suất hiện hành thay vì câu thiếu dữ liệu chung.
- Một số ca chi phí xe xăng, ưu đãi trả góp, màu còn hàng, cửa hàng gần nhất và đặt cọc thiếu dữ liệu hoặc tool thật. Không thể trả số/địa chỉ/đơn đặt cọc đã xác minh từ Data v4 hiện tại.
- Server localhost:8765 đã được khởi động lại sau sửa và `/api/health` trả `jev_ready=true`, `ai_writer_enabled=true`. Cần người dùng refresh trang thử nếu trình duyệt còn trạng thái cũ.

## Bổ sung 2026-10-14 — trả thông tin liên quan khi thiếu chứng cứ trực tiếp

Người dùng yêu cầu câu như “chống cháy” không có data trực tiếp vẫn phải cho thông tin liên quan, nhưng không fix cứng. Trước sửa, live “Xe nào chống cháy tốt nhất?” chọn hai tài liệu `common-battery_safety` đúng chủ đề nhưng trả câu thiếu dữ liệu chung; “Xe nào đi ngập nước an toàn nhất?” chọn `none` mặc dù Data v4 có hướng dẫn khi ngập.

- `source_answers.py`: thêm `related_document_items` chọn đoạn tài liệu cùng cụm nội dung câu hỏi. Dùng tần suất cụm trong cả corpus để ưu tiên cụm đặc trưng, tránh chọn tài liệu chỉ trùng từ phổ biến; chỉ lấy tối đa hai đoạn, bỏ heading Markdown, giữ nguồn. Đây là lọc tài liệu, không phải khẳng định trực tiếp hay đáp án mẫu.
- `logic.py`: khi AI chọn `related_only/uncertain`, hiển thị đoạn tài liệu đã chọn nếu qua lọc; Writer viết ngắn và semantic verifier kiểm, không lưu FAQ như đáp án trực tiếp. Khi AI chọn `none`, tra lại tài liệu Data v4 đúng phạm vi và nâng lên `related_only` nếu qua cùng bộ lọc; không tự nâng thành `direct`.
- Kiểm cục bộ: câu chống cháy chọn đúng hai đoạn an toàn pin; câu giá thay pin Evo không lôi chính sách thuê pin chỉ vì cùng từ “pin”; câu ngập nước chọn hướng dẫn tránh vùng ngập.
- Kiểm live sau sửa: “Xe nào chống cháy tốt nhất?” → `related_only`, nói chưa đủ căn cứ xếp hạng, nêu BMS chỉ giảm rủi ro và pin vẫn có thể chập cháy, có nguồn; Writer được kiểm và áp dụng. “Xe nào đi ngập nước an toàn nhất?” → `related_only` từ tài liệu tìm bổ sung, nêu chưa thể xếp hạng và hướng dẫn tránh ngập/ngừng dùng khi có dấu hiệu bất thường, có nguồn; Writer được kiểm và áp dụng. “Chi phí thay pin Evo bao nhiêu?” → vẫn `related_only` với câu thiếu chứng cứ, không nêu phí thuê thay cho giá thay pin. Ca ABS trước sửa trả `no_evidence`; thay đổi này không can thiệp nhánh feature gap.

Giới hạn: bộ lọc cụm từ có thể bỏ sót tài liệu chỉ diễn đạt bằng đồng nghĩa; AI đôi khi chọn `none` và không có đoạn qua lọc. Chỉ nói thiếu dữ liệu trực tiếp trong trường hợp đó. Chưa có đo lại cả 100 câu cho bổ sung này.
