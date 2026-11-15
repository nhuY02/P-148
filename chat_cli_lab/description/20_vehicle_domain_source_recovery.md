# Nhật ký 20 — Tra dữ liệu cho câu hỏi về xe

Ngày 2026-10-13/14. Người dùng yêu cầu: câu hoàn toàn không liên quan xe thì từ chối bằng intent `out_of_scope` đã có; câu có liên quan xe phải tra dữ liệu, không từ chối chỉ vì AI chọn nguồn sai. Trước sửa, ca “Xe nào có ABS và giá dưới 15 triệu?” rơi `none` vì `invalid_read_request`; “Xe nào có ABS?” cần ba lượt planner và một lượt repair.

## Thay đổi

- `logic.py`: Jev `out_of_scope` hoặc `unclear` không chặn sớm nếu câu có tín hiệu xe rõ. Với feature đã biết, code rà 19 xe active và RAG đủ điều kiện: fact structured có nguồn thì chọn trực tiếp cho Writer; không có fact hoặc đoạn tài liệu nhắc feature thì trả thiếu xác nhận đúng chủ đề. Câu hỏi ghép giá không liệt kê xe như thể đã xác nhận có feature. AI chọn sai nguồn của câu về xe là chẩn đoán truy xuất, không phải lý do từ chối. Fact đúng trường của một xe có thể được code lấy lại khi AI chọn sai.
- `source_answers.py`: thêm record feature có nguồn vào pool; đặt sau toàn bộ variant catalog để giữ ID variant cũ. Rà coverage phân biệt feature supported/not_supported/unknown; unknown không thành false. Code lấy fact chính xác theo xe/field khi cần.
- `source_context.py`: lượt đầu mở fact theo xe/field/intent, còn nguồn khác trong phạm vi đưa vào mục lục. Intent tư vấn chỉ mở catalog cơ bản và mục lục range. `read_ids` lạ bị bỏ qua và đếm trong trace; ID hợp lệ vẫn được mở, không dùng preview làm fact.
- `providers.py`: sửa prompt cho shortlist, query facets là gợi ý, không coi nguồn vắng khỏi mục lục giới hạn là không tồn tại.
- `jev_faq_lab_server.py`: thêm coverage/recovery và số read ID bị loại vào trace trang thử. Không sửa Data v4 hoặc FAQ thật.

## Kiểm thực tế

- Kiểm cục bộ bằng Python bundled: feature ABS có 0 fact và 0 đoạn RAG khớp alias trong 230 đoạn đủ điều kiện; USB có 6 fact supported. Mô phỏng một read ID lạ cộng một ID hợp lệ: ID lạ bị loại, planner tiếp tục mở ID hợp lệ ở lượt hai. Rà lại ID `catalog:vinfast-evo:price_vnd:variant:71` trong code mới trùng ID đang có trong FAQ JSON; không còn lệch thành `variant:98`.
- Live `/api/full`, trang thử dùng Jev trước và bỏ FAQ: “Xe nào có ABS?” → Jev `vehicle_info`, route `no_evidence`, rà 19 xe/230 đoạn, 0 planner call, không gọi Writer hay lưu FAQ. “Xe nào có ABS và giá dưới 15 triệu?” → `no_evidence`, nêu chưa xác nhận ABS nên chưa lọc được cả tính năng lẫn giá, 0 planner call. Đây là kết luận về dữ liệu đã tra theo alias hiện biết, không khẳng định mọi xe không có ABS.
- “Xe nào có cổng sạc USB?” → Jev `vehicle_info`, code chọn 6 fact supported có nguồn, 0 planner call, Writer viết và được chấp nhận; không đưa fact negative/unknown vào danh sách xe có USB.
- “Giá xe Evo là bao nhiêu?” → route `source_lookup`, Writer validated, fact giá gồm/chưa gồm pin đúng ID; bản cuối 1 planner call, 10.726 ký tự và 5.230 prompt tokens. Lượt trước khi thu gọn theo xe (cùng câu, khác lần chạy) là 74.067 ký tự và 27.621 prompt tokens; hai lượt mẫu không phải thống kê trung bình/chi phí tiền.
- “Tôi là học sinh, nên mua xe nào?” → sau khi thu gọn riêng recommendation: `related_only`, 3 gợi ý có nguồn và hỏi tuổi/ngân sách, Writer validated; 2 planner calls, 23.017 và 25.080 ký tự. AI có đưa 1 read ID sai ở mỗi lượt, code loại ID đó và vẫn trả lời. Phiên bản shortlist trung gian trước sửa cần 3 planner calls với khoảng 99–100 nghìn ký tự/lượt và chỉ nêu 1 mẫu.
- “Hôm nay thời tiết thế nào?” → Jev `out_of_scope`, từ chối, 0 planner call.

## Tự rà và giới hạn

Đã kiểm lại sau sửa cuối trên server localhost PID 30616: giá Evo vẫn trực tiếp, ID variant `71` giữ nguyên. Feature USB/ABS và học sinh đã chạy live trên phiên code trước sửa thứ tự thêm feature; sửa cuối chỉ chuyển vị trí thêm feature để bảo toàn ID cũ, kiểm cục bộ xác nhận số fact không đổi. Không có số tiền billed/turn. Câu hỏi xe không nhận diện được feature/field vẫn cần AI planner; shortlist giới hạn có thể bỏ sót nguồn chưa được yêu cầu mở. `out_of_scope` của Jev được guard bằng tín hiệu xe đơn giản, không chứng minh mọi phân loại đều đúng. Cần đánh giá thêm trên bộ câu rộng trước khi dùng production.
