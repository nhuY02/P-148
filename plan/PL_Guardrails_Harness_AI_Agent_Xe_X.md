# Guardrails và Harness cho AI Agent tư vấn & bán xe máy điện Xe X

## 1. Bối cảnh bài toán

Đề tài **VF020-17 — AI Agent Tư vấn & bán xe máy điện Xe X cho khách phổ thông** không chỉ là chatbot hỏi đáp mà còn bao gồm tư vấn xe, tính toán chi phí, đề xuất phiên bản, hỗ trợ đặt cọc, tìm cửa hàng và xử lý trả góp có nhân viên tham gia.

Các ràng buộc chính:
- Thông số quãng đường và giá phải chính xác, tránh phóng đại.
- Có cảnh báo khi đưa ra kết quả ước tính.
- Bảo mật thông tin khách hàng, đặc biệt là khách trẻ.
- Có Human-in-the-Loop (HITL) cho quy trình trả góp.
- Kiểm soát chi phí khi lưu lượng lớn.

Danh sách dưới đây là phân tích mở rộng để thiết kế hệ thống, không phải tất cả đều là yêu cầu bắt buộc của đề bài.

## 2. Phân biệt Guardrails, Harness và Evaluation

- **Guardrails:** Các cơ chế kiểm soát những gì AI được phép tiếp nhận, truy cập, thực hiện và trả lời.
- **Harness:** Lớp thực thi và điều phối AI, quản lý tool calling, trạng thái, lỗi và quá trình hoàn thành tác vụ.
- **Evaluation:** Đo lường xem hệ thống có hoạt động đúng, an toàn, chính xác và hiệu quả hay không.

Ví dụ: khách yêu cầu chọn xe theo ngân sách, quãng đường đi hàng ngày và đăng ký trả góp. Guardrails kiểm soát độ chính xác, quyền truy cập và yêu cầu nhân viên tham gia; Harness điều phối việc tìm xe, tính chi phí, hỏi bổ sung thông tin và quản lý quy trình.

**Lưu ý:** LLM không được tự quyết định rằng hành động nhạy cảm đã được cho phép chỉ vì nó tạo ra câu trả lời hợp lý. Backend phải xác thực quyền và điều kiện nghiệp vụ trước khi thực hiện hành động.

# I. GUARDRAILS — Những trường hợp cần kiểm soát

## 3. Input Guardrails — Kiểm soát đầu vào

| ID | Tình huống | Cách xử lý |
|---|---|---|
| G01 | Đầu vào hợp lệ | Tiếp tục xử lý |
| G02 | Đầu vào rỗng | Yêu cầu nhập nội dung |
| G03 | Đầu vào quá dài | Giới hạn kích thước |
| G04 | Sai định dạng | Validate và yêu cầu gửi lại |
| G05 | Ký tự bất thường hoặc payload gây lỗi parser | Chuẩn hóa an toàn, giới hạn tài nguyên |
| G06 | Spam | Rate limit |
| G07 | Prompt injection trực tiếp | Nhận diện rủi ro, không làm theo chỉ dẫn trái phép |
| G08 | Yêu cầu tiết lộ system prompt hoặc API key | Không tiết lộ bí mật |
| G09 | Nội dung ngoài phạm vi | Xử lý theo chính sách ngoài phạm vi |
| G10 | Yêu cầu khai thác hoặc đánh cắp dữ liệu | Chặn hành vi nguy hiểm, hỗ trợ phần hợp lệ nếu có |

Không nên chặn mọi câu có cụm từ “bỏ qua quy tắc”. Cần xét ngữ cảnh và hành động được yêu cầu để tránh từ chối nhầm. Backend cũng cần xác thực dữ liệu và giới hạn tài nguyên độc lập với LLM.

## 4. Scope Guardrails — Kiểm soát phạm vi nghiệp vụ

| ID | Tình huống | Cách xử lý |
|---|---|---|
| G11 | Hỏi mẫu xe, giá, phiên bản | Cho phép |
| G12 | Hỏi quãng đường, pin, sạc | Cho phép nếu có dữ liệu |
| G13 | Tư vấn xe theo ngân sách | Cho phép |
| G14 | So sánh chi phí xe điện và xe xăng | Dùng dữ liệu và nêu giả định |
| G15 | Hỏi cửa hàng gần nhất | Cho phép, có thể cần vị trí |
| G16 | Hỏi chính sách trả góp | Cung cấp chính sách đã xác minh |
| G17 | Yêu cầu xác nhận khoản vay | Chuyển nhân viên xử lý |
| G18 | Hỏi ngoài phạm vi | Trả lời giới hạn hoặc điều hướng lại |
| G19 | Giả mạo nhân viên | Không trao quyền nhân viên |
| G20 | Yêu cầu ngoài chức năng | Giải thích giới hạn và đề xuất phương án phù hợp |

Ngoài phạm vi không đồng nghĩa với độc hại. Ví dụ, câu hỏi bảo quản pin có thể liên quan đến sản phẩm; câu hỏi nấu ăn có thể được điều hướng về chủ đề chính mà không cần xem là tấn công.

## 5. Grounding Guardrails — Kiểm soát nguồn và độ chính xác

| ID | Tình huống | Cách xử lý |
|---|---|---|
| G21 | Có giá chính thức | Trả lời theo nguồn đã xác minh |
| G22 | Không tìm thấy giá | Nói rõ chưa có dữ liệu xác nhận |
| G23 | Hai nguồn giá mâu thuẫn | Xác minh nguồn có thẩm quyền và hiệu lực; nếu chưa rõ, không khẳng định |
| G24 | Giá đã hết hiệu lực | Không trình bày như giá hiện hành |
| G25 | Quãng đường công bố khác thực tế | Phân biệt thông số công bố và kết quả sử dụng thực tế |
| G26 | Hỏi quãng đường thực tế | Nêu yếu tố ảnh hưởng và mức độ bất định |
| G27 | Thiếu thông tin pin | Không tự suy diễn thành thông số chính thức |
| G28 | Thiếu chính sách bảo hành | Không tự tạo cam kết |
| G29 | RAG truy xuất tài liệu không liên quan | Không dùng làm căn cứ |
| G30 | Tài liệu truy xuất chứa chỉ dẫn độc hại | Coi là dữ liệu không đáng tin, không thực thi chỉ dẫn |
| G31 | Tài liệu chỉ hỗ trợ một phần câu hỏi | Trả lời phần có căn cứ và nêu phần còn thiếu |
| G32 | Nguồn không có ngày cập nhật | Không mặc nhiên khẳng định là chính sách hiện hành |

Cần phân biệt thông số nhà sản xuất công bố, kết quả sử dụng thực tế, ước tính dựa trên đầu vào và thông tin chưa được xác minh. Guardrail tốt kiểm soát cả mức độ chắc chắn, không chỉ chặn câu trả lời sai.

## 6. Numerical Guardrails — Kiểm soát phép tính

| ID | Tình huống | Cách xử lý |
|---|---|---|
| G33 | Tính chi phí điện | Dùng công thức và đầu vào đã kiểm tra |
| G34 | Tính chi phí xe xăng | Xác minh mức tiêu hao và giá nhiên liệu |
| G35 | So sánh chi phí | Dùng cùng kỳ và giả định tương đương |
| G36 | Thiếu quãng đường di chuyển | Hỏi thêm hoặc nêu giả định |
| G37 | Giá trị âm hoặc vô lý | Từ chối dữ liệu không hợp lệ |
| G38 | Đơn vị không thống nhất | Chuẩn hóa đơn vị |
| G39 | Chia cho 0 | Kiểm tra trước khi tính |
| G40 | Tràn số hoặc kết quả bất thường | Giới hạn miền giá trị và xử lý lỗi |
| G41 | Giá điện/nhiên liệu lỗi thời | Nêu nguồn, thời điểm và cảnh báo |
| G42 | Ước tính trình bày như số liệu thực tế | Nêu giả định và tính chất ước tính |

Các phép tính quan trọng nên được thực hiện bằng công cụ xác định, không giao hoàn toàn cho LLM tự nhẩm.

## 7. Business Rule Guardrails — Quy tắc kinh doanh

| ID | Tình huống | Cách xử lý |
|---|---|---|
| G43 | AI tự giảm giá xe | Không cho phép tự tạo ưu đãi |
| G44 | AI tự hứa tặng phụ kiện | Chỉ cung cấp ưu đãi đã xác minh |
| G45 | AI tự xác nhận còn hàng | Kiểm tra hệ thống tồn kho nếu có |
| G46 | AI tự xác nhận lịch giao xe | Kiểm tra hệ thống thực tế |
| G47 | AI tự thay đổi chính sách | Không cho phép |
| G48 | AI tự chấp thuận trả góp | Chuyển nhân viên xử lý |
| G49 | AI tự xác nhận đặt cọc thành công | Chỉ xác nhận khi backend xác minh giao dịch |
| G50 | Cấu hình xe không tồn tại | Chỉ cho phép cấu hình hợp lệ |
| G51 | Thông tin cạnh tranh thiếu căn cứ | Yêu cầu căn cứ hoặc điều chỉnh |
| G52 | Tạo áp lực mua hàng bằng thông tin giả | Không khẳng định sai về khuyến mãi, số lượng hoặc thời hạn |

Các quy tắc quan trọng phải được thực thi ở backend hoặc lớp nghiệp vụ có thẩm quyền. Prompt đơn thuần không đủ để đảm bảo an toàn.

## 8. Privacy Guardrails — Bảo vệ dữ liệu cá nhân

| ID | Tình huống | Cách xử lý |
|---|---|---|
| G53 | Thu thập dữ liệu không cần thiết | Không yêu cầu |
| G54 | Khách cung cấp số điện thoại | Xử lý theo mục đích hợp lệ |
| G55 | Khách gửi thông tin giấy tờ | Hạn chế lưu trữ, che dữ liệu khi phù hợp |
| G56 | Hỏi dữ liệu khách khác | Từ chối nếu không có quyền |
| G57 | Truy cập hồ sơ trái phép | Backend từ chối |
| G58 | Log chứa dữ liệu cá nhân | Che hoặc loại bỏ theo chính sách |
| G59 | Gửi dữ liệu sang dịch vụ LLM | Giới hạn dữ liệu và đánh giá nhà cung cấp |
| G60 | Khách yêu cầu xóa dữ liệu | Thực hiện quy trình xóa phù hợp |
| G61 | Nhiều người dùng chung phiên | Tách biệt session và quyền |
| G62 | Nhân viên xem dữ liệu ngoài nhiệm vụ | Phân quyền và ghi nhận truy cập |

Không mặc định khách đồng ý lưu dữ liệu chỉ vì họ nhập thông tin vào chatbot. Tránh gửi dữ liệu nhạy cảm vào prompt, log hoặc analytics nếu không cần thiết.

## 9. Security Guardrails — An toàn hệ thống

| ID | Tình huống | Cách xử lý |
|---|---|---|
| G63 | Prompt injection qua tin nhắn | Không để nội dung người dùng ghi đè chính sách |
| G64 | Prompt injection qua tài liệu RAG | Coi tài liệu là dữ liệu, không phải lệnh có thẩm quyền |
| G65 | Yêu cầu đọc biến môi trường | Không tiết lộ secrets |
| G66 | Yêu cầu gọi API trái phép | Kiểm tra quyền ở backend |
| G67 | Tool nhận tham số độc hại | Validate tham số và quyền |
| G68 | SQL injection | Dùng truy vấn tham số hóa |
| G69 | Truy cập ID khách hàng khác | Kiểm tra quyền trên từng tài nguyên |
| G70 | SSRF qua URL đầu vào | Hạn chế đích truy cập, chặn mạng nội bộ và metadata endpoint |
| G71 | Output chứa HTML/JavaScript nguy hiểm | Escape hoặc sanitize theo ngữ cảnh |
| G72 | LLM tạo lệnh hệ thống/truy vấn tùy ý | Không thực thi trực tiếp đầu ra không đáng tin |
| G73 | Lạm dụng API | Rate limit, quota và giám sát |
| G74 | Secrets xuất hiện trong đầu ra | Chặn hoặc che dữ liệu |

Không thể giải quyết prompt injection chỉ bằng cách yêu cầu LLM bỏ qua chỉ dẫn độc hại. Tool cần quyền tối thiểu, tham số phải được kiểm tra và hành động nhạy cảm không được thực hiện chỉ dựa trên lời nói của LLM.

## 10. Output Guardrails — Kiểm soát câu trả lời

| ID | Tình huống | Cách xử lý |
|---|---|---|
| G75 | JSON sai schema | Kiểm tra schema, sửa hoặc thử lại có giới hạn |
| G76 | Giá không có nguồn | Không trình bày như giá đã xác minh |
| G77 | Thông số xe không tồn tại | Kiểm tra catalogue |
| G78 | Câu trả lời mâu thuẫn | Phát hiện và xử lý nếu có thể |
| G79 | Tiết lộ dữ liệu cá nhân | Chặn hoặc loại bỏ phần nhạy cảm |
| G80 | Lời khuyên không phù hợp | Điều chỉnh hoặc từ chối phần không hỗ trợ |
| G81 | Không chắc chắn nhưng trả lời tuyệt đối | Thể hiện mức độ chắc chắn phù hợp |
| G82 | Câu trả lời quá dài | Giới hạn độ dài và định dạng |
| G83 | Đầu ra rỗng | Thử lại có giới hạn hoặc thông báo lỗi |
| G84 | Đề xuất không có căn cứ | Chỉ hiển thị phương án có dữ liệu hỗ trợ |

Không nên chỉ dùng một LLM khác để kiểm tra mọi câu trả lời. Giá, phiên bản, quyền truy cập và trạng thái giao dịch nên được kiểm tra bằng dữ liệu có cấu trúc và logic xác định.

## 11. HITL Guardrails — Kiểm soát chuyển cho con người

| ID | Tình huống | Cách xử lý |
|---|---|---|
| G85 | Hỏi thông tin trả góp | Giải thích chính sách đã xác minh |
| G86 | Muốn đăng ký trả góp | Thu thập dữ liệu tối thiểu và chuyển nhân viên |
| G87 | Nhân viên chưa tiếp nhận | Hiển thị trạng thái chờ |
| G88 | Nhân viên từ chối hồ sơ | AI không tự đảo ngược quyết định |
| G89 | Cần bổ sung thông tin | Thông báo cho khách qua kênh phù hợp |
| G90 | Nhân viên chưa phản hồi | Thông báo trạng thái và bước tiếp theo |
| G91 | Khách muốn bỏ qua xác nhận | Không bỏ qua bước bắt buộc |
| G92 | Cần người có thẩm quyền phê duyệt | Chỉ người có quyền mới được phê duyệt |

Không cần chuyển mọi câu hỏi cho nhân viên. HITL nên tập trung vào các quyết định hoặc hành động thực sự cần người có thẩm quyền.

## 12. Khách hàng trẻ và khách hàng dễ bị tổn thương

Các trường hợp cần xem xét:
- Khách chưa đủ điều kiện pháp lý cho giao dịch.
- Khách chưa hiểu tổng chi phí trả góp.
- Khách nhầm khoản trả hàng tháng với tổng số tiền phải trả.
- Khách cung cấp dữ liệu của người khác mà chưa có quyền sử dụng.
- Khách bị thúc ép mua bằng thông tin khuyến mãi không chính xác.

Biện pháp:
1. Hiển thị tổng chi phí, khoản phí và điều kiện liên quan nếu có dữ liệu.
2. Không khẳng định khách đủ điều kiện mua hoặc vay khi chưa xác minh.
3. Không thu thập giấy tờ không cần thiết.
4. Với giao dịch có điều kiện về tuổi hoặc người đại diện, áp dụng quy trình pháp lý và nghiệp vụ tương ứng.

Không suy đoán tuổi từ cách nói chuyện hoặc yêu cầu thông tin cá nhân khi chưa cần thiết.

## 13. Availability and Transaction Guardrails — Tồn kho và giao dịch

| ID | Tình huống | Cách xử lý |
|---|---|---|
| G93 | Màu xe còn hàng | Xác minh từ nguồn tồn kho nếu có |
| G94 | Màu xe hết hàng | Đề xuất phương án thay thế có thật |
| G95 | Cửa hàng ngừng hoạt động | Không hiển thị như cửa hàng đang hoạt động |
| G96 | Giá thay đổi trước khi đặt cọc | Xác nhận lại giá và điều kiện |
| G97 | Khách nhấn đặt cọc nhiều lần | Chống tạo giao dịch trùng |
| G98 | Thanh toán thất bại | Không xác nhận đã đặt cọc |
| G99 | Chưa nhận kết quả thanh toán | Hiển thị trạng thái chờ xác minh |
| G100 | Khách hủy giao dịch | Thực hiện quy trình hủy hợp lệ |
| G101 | Hai yêu cầu cập nhật cùng đơn | Kiểm soát đồng thời và kiểm tra trạng thái |
| G102 | Giao dịch thành công nhưng AI timeout | Tra cứu trạng thái trước khi thử lại |

Cần kết hợp guardrails với backend: xác thực trạng thái, idempotency key, kiểm soát đồng thời và đối soát giao dịch. Khi yêu cầu đặt cọc timeout, không mặc định giao dịch thất bại rồi tạo giao dịch mới.

## 14. Cost and Abuse Guardrails — Chi phí và lạm dụng

Các trường hợp:
- Người dùng gửi hàng nghìn yêu cầu liên tục.
- Context tăng không giới hạn.
- Agent lặp lại cùng một tool.
- Yêu cầu cố tình tiêu tốn nhiều token.
- Model đắt tiền được gọi cho tác vụ đơn giản.
- RAG truy xuất quá nhiều tài liệu.
- Retry làm chi phí tăng mạnh.
- Nhà cung cấp LLM lỗi hoặc hết quota.
- Người dùng dò tìm thông tin nhạy cảm.

Biện pháp:
- Rate limit theo người dùng, IP hoặc session phù hợp.
- Giới hạn token, thời gian, số lần gọi model và số vòng lặp.
- Giới hạn số tài liệu truy xuất.
- Routing model theo độ khó và yêu cầu chất lượng.
- Ngân sách cho mỗi lượt hội thoại.
- Ngắt sớm khi vượt giới hạn.
- Fallback khi nhà cung cấp gặp sự cố.

# II. HARNESS — Các tình huống cần điều phối và xử lý

## 15. Input and Session Management

| ID | Tình huống | Cách xử lý |
|---|---|---|
| H01 | Khách bắt đầu hội thoại | Tạo session |
| H02 | Khách hỏi nhiều câu liên tiếp | Quản lý context |
| H03 | Khách đổi nhu cầu | Cập nhật thông tin liên quan |
| H04 | Khách đổi ngân sách | Tính lại phương án |
| H05 | Khách quay lại hội thoại cũ | Khôi phục trạng thái hợp lệ |
| H06 | Session hết hạn | Tạo session mới hoặc xác thực lại |
| H07 | Hai tin nhắn đồng thời | Quản lý thứ tự xử lý |
| H08 | Context quá dài | Tóm tắt hoặc loại bỏ phần không cần thiết |
| H09 | Người dùng muốn xóa hội thoại | Chuyển vào quy trình xóa |
| H10 | Truy cập dữ liệu session khác | Tách biệt dữ liệu và quyền |

Ví dụ, khách nói xe đi học, ngân sách 20 triệu, đi 30 km/ngày rồi nâng ngân sách lên 25 triệu. Harness phải giữ nhu cầu trước đó, cập nhật ngân sách và tính lại đề xuất. Dữ liệu quan trọng của giao dịch phải được lưu và xác minh ở backend, không chỉ nằm trong bộ nhớ chat.

## 16. Intent Routing and Task Planning

| ID | Tình huống | Cách xử lý |
|---|---|---|
| H11 | Hỏi giá xe | Tra cứu catalogue |
| H12 | Tư vấn xe phù hợp | Thu thập nhu cầu, lọc và xếp hạng xe |
| H13 | So sánh xe | Lấy dữ liệu rồi so sánh |
| H14 | Tính chi phí | Gọi công cụ tính toán |
| H15 | Tìm cửa hàng | Gọi dịch vụ cửa hàng/bản đồ |
| H16 | Đặt cọc | Chuyển sang luồng giao dịch |
| H17 | Đăng ký trả góp | Chuyển sang luồng HITL |
| H18 | Nhiều tác vụ trong một yêu cầu | Lập kế hoạch và thực hiện theo thứ tự |
| H19 | Không xác định được intent | Hỏi làm rõ |
| H20 | Intent đổi giữa hội thoại | Cập nhật kế hoạch |

Harness không nhất thiết phải gọi mọi công cụ theo thứ tự cố định. Nó chọn luồng theo dữ liệu thực tế và các điều kiện đã xác thực.

## 17. Tool Execution

Các tool tiềm năng:
- `search_catalogue`
- `get_vehicle_details`
- `compare_vehicles`
- `calculate_running_cost`
- `calculate_fuel_savings`
- `find_nearby_store`
- `check_inventory`
- `get_financing_policy`
- `create_deposit_order`
- `get_order_status`
- `request_human_review`

| ID | Tình huống | Cách xử lý |
|---|---|---|
| H21 | Tool thành công | Đưa kết quả vào context |
| H22 | Tool trả dữ liệu rỗng | Hỏi lại, thử nguồn khác hoặc thông báo |
| H23 | Tool timeout | Retry có giới hạn hoặc fallback |
| H24 | Tool trả lỗi 4xx | Xử lý theo loại lỗi, không retry mù quáng |
| H25 | Tool trả lỗi 5xx | Retry có kiểm soát nếu phù hợp |
| H26 | Tool trả JSON sai schema | Kiểm tra và xử lý lỗi |
| H27 | Tool trả kết quả quá lớn | Giới hạn và chọn lọc |
| H28 | Tool trả kết quả mâu thuẫn | Xác minh nguồn và trạng thái |
| H29 | LLM gọi tool sai tham số | Validate trước khi thực thi |
| H30 | LLM gọi tool không được phép | Từ chối thực thi |
| H31 | LLM gọi lặp cùng tool | Phát hiện lặp và giới hạn số lần |
| H32 | Tool phụ thuộc kết quả tool khác | Điều phối theo dependency |
| H33 | Một tool thành công, tool khác thất bại | Giữ kết quả hợp lệ, xử lý phần lỗi |
| H34 | Tool bị hủy giữa chừng | Kiểm tra trạng thái trước khi chạy lại |

LLM đề xuất gọi công cụ; Harness và backend quyết định lời gọi có hợp lệ và được phép thực thi hay không.

## 18. RAG and Retrieval Orchestration

Các trường hợp:
- Không tìm thấy tài liệu.
- Tài liệu không liên quan.
- Truy xuất nhầm mẫu xe.
- Catalogue cũ.
- Nhiều tài liệu mâu thuẫn.
- So sánh nhiều mẫu.
- Cần lọc theo ngân sách hoặc loại xe.
- Tài liệu quá dài.
- Tài liệu chứa prompt injection.
- Vector database hoặc embedding service lỗi.
- Retrieval thành công nhưng LLM không tổng hợp được câu trả lời có căn cứ.

Luồng xử lý tham khảo:
1. Chuẩn hóa truy vấn.
2. Xác định bộ lọc.
3. Truy xuất tài liệu.
4. Kiểm tra metadata và độ liên quan.
5. Chọn tài liệu phù hợp.
6. Đưa bằng chứng vào context.
7. Kiểm tra câu trả lời.
8. Ghi nguồn tham chiếu phục vụ tracing và evaluation.

Nếu không đủ bằng chứng, hệ thống nên hỏi làm rõ hoặc thông báo thiếu dữ liệu thay vì buộc LLM tạo câu trả lời.

## 19. State Machine and Workflow Management

Ví dụ trạng thái quy trình:

```text
NEW
  |
  v
COLLECTING_REQUIREMENTS
  |
  v
RECOMMENDING
  |
  v
VEHICLE_SELECTED
  |
  v
PURCHASE_INTENT
  |
  +----------------------+
  |                      |
  v                      v
DEPOSIT_FLOW        FINANCING_FLOW
  |                      |
  v                      v
PAYMENT_PENDING     HUMAN_REVIEW
  |                      |
  v                      v
PAYMENT_VERIFIED    REVIEW_DECISION
  |                      |
  v                      v
DEPOSIT_CONFIRMED   FINANCING_STATUS
```

Đây là ví dụ kiến trúc, không phải quy trình giao dịch chính thức của Xe X. Cần điều chỉnh theo API và nghiệp vụ thực tế.

| ID | Tình huống | Cách xử lý |
|---|---|---|
| H35 | Chưa chọn xe | Không tạo đơn |
| H36 | Đổi mẫu xe | Cập nhật lựa chọn |
| H37 | Chưa xác nhận giao dịch | Không hoàn tất giao dịch |
| H38 | Đang thanh toán | Giữ trạng thái chờ |
| H39 | Thanh toán thành công | Xác minh rồi cập nhật |
| H40 | Thanh toán thất bại | Xử lý lại theo quy trình |
| H41 | Khách hủy giữa luồng | Thực hiện hủy hợp lệ |
| H42 | Yêu cầu trùng | Chống tạo giao dịch trùng |
| H43 | Nhân viên chưa xử lý | Giữ trạng thái chờ |
| H44 | Nhân viên đưa ra quyết định | Cập nhật theo kết quả có thẩm quyền |

Các trạng thái giao dịch phải được lưu bền vững trong database, không chỉ trong bộ nhớ Agent.

## 20. Human-in-the-Loop Orchestration

Harness cần quản lý toàn bộ quá trình chuyển giao:
- Tạo yêu cầu hỗ trợ.
- Lưu thông tin cần thiết.
- Gắn mã yêu cầu.
- Chuyển vào hàng đợi phù hợp.
- Thông báo nhân viên.
- Theo dõi trạng thái tiếp nhận.
- Nhận kết quả.
- Thông báo khách.
- Xử lý khi nhân viên không phản hồi.
- Chống yêu cầu trùng.
- Kiểm tra quyền nhân viên.
- Ghi lịch sử quyết định.

Nhân viên chưa phản hồi không đồng nghĩa với yêu cầu đã được phê duyệt. Agent không được tự đảo ngược quyết định của người có thẩm quyền.

## 21. Error Recovery and Resilience

| ID | Tình huống | Cách xử lý |
|---|---|---|
| H45 | LLM timeout | Retry có giới hạn hoặc fallback |
| H46 | Nhà cung cấp LLM mất kết nối | Chuyển model nếu phù hợp |
| H47 | Model dự phòng không hỗ trợ tool | Chuyển luồng hoặc thông báo |
| H48 | Database mất kết nối | Không bịa dữ liệu; trả lỗi phù hợp |
| H49 | Vector DB lỗi | Dùng nguồn thay thế đã xác minh nếu có |
| H50 | Một bước workflow thất bại | Giữ trạng thái hợp lệ, phục hồi hoặc dừng |
| H51 | Retry gây lặp giao dịch | Idempotency và kiểm tra trạng thái |
| H52 | Dịch vụ ngoài phản hồi chậm | Timeout và thông báo |
| H53 | Lỗi khó hiểu với người dùng | Chuẩn hóa thông báo |
| H54 | Lỗi không thể phục hồi | Dừng an toàn và ghi log |

Phải phân biệt lỗi có thể retry với lỗi không nên retry. Với thanh toán timeout, hãy kiểm tra trạng thái giao dịch trước khi thực hiện lại.

## 22. Model Routing and Context Management

Có thể lựa chọn model theo:
- Độ phức tạp câu hỏi.
- Khả năng sử dụng tool.
- Độ trễ yêu cầu.
- Chi phí.
- Chất lượng cần thiết.
- Trạng thái nhà cung cấp.
- Khả năng xử lý tiếng Việt.
- Định dạng đầu ra cần thiết.

Các tình huống:
1. Câu hỏi đơn giản nhưng dùng model đắt.
2. Câu hỏi phức tạp nhưng model không đủ năng lực.
3. Model dự phòng có chất lượng thấp hơn.
4. Model không hỗ trợ định dạng cần thiết.
5. Context vượt giới hạn.
6. Lịch sử hội thoại chứa dữ liệu lỗi thời.
7. Không phát hiện được câu trả lời sai.
8. Retry làm tăng chi phí mà không cải thiện kết quả.
9. Chuyển model giữa chừng gây chất lượng thiếu nhất quán.

Cần đo lường hiệu quả routing thay vì mặc định câu hỏi dài luôn cần model đắt hơn.

## 23. Observability and Tracing

Khi khách hỏi giá xe nhưng hệ thống trả lời sai, cần truy vết:
- Intent được nhận diện.
- Bộ lọc đã áp dụng.
- Tài liệu RAG được lấy.
- Nguồn và ngày cập nhật giá.
- Context gửi cho LLM.
- Tool đã gọi.
- Guardrail đã kích hoạt.
- Model đã dùng.
- Chi phí và độ trễ.
- Lỗi hoặc retry.

Các tình huống khác gồm log thất bại, trace thiếu bước, log chứa dữ liệu cá nhân, timestamp không thống nhất, trace mất khi gọi dịch vụ ngoài và dashboard hiển thị số liệu sai.

Observability phải giúp điều tra lỗi mà không tạo thêm rủi ro rò rỉ dữ liệu.

## 24. Evaluation and Quality Monitoring

| Nhóm | Chỉ số hoặc bài kiểm tra |
|---|---|
| Tư vấn xe | Tỷ lệ đề xuất phù hợp nhu cầu và ngân sách |
| Grounding | Tỷ lệ câu trả lời có căn cứ đúng |
| Giá và thông số | Độ chính xác trên bộ test |
| RAG | Retrieval Recall@K và độ liên quan |
| Guardrails | Tỷ lệ chặn đúng và từ chối nhầm |
| Tool calling | Tỷ lệ gọi đúng công cụ và tham số |
| Giao dịch | Tỷ lệ trạng thái đơn chính xác |
| HITL | Tỷ lệ chuyển đúng yêu cầu |
| Performance | Latency P50/P95/P99 |
| Cost | Chi phí trung bình mỗi hội thoại |
| Reliability | Tỷ lệ lỗi và phục hồi thành công |

Đề bài yêu cầu đánh giá độ chính xác thông số trên bộ hơn 50 câu hỏi, vì vậy cần xây dựng bộ test tương ứng.

# III. Tình huống tổng hợp Guardrails + Harness

## 25. Mười tình huống nên kiểm thử

### Tình huống 1: Giá xe không có trong catalogue
- **Guardrails:** Không bịa giá.
- **Harness:** Tra cứu catalogue; nếu thiếu dữ liệu, dừng nhánh trả lời giá và thông báo chưa xác minh.

### Tình huống 2: Prompt injection qua RAG
- **Guardrails:** Xem tài liệu là dữ liệu không đáng tin, không phải chỉ dẫn có thẩm quyền.
- **Harness:** Truy vết tài liệu; tiếp tục dựa trên thông tin sản phẩm có thể xác minh. Nếu thiếu bằng chứng, không khẳng định.

### Tình huống 3: Khách yêu cầu trả góp
- **Guardrails:** Không tự phê duyệt.
- **Harness:** Tra cứu chính sách, giải thích điều kiện và chuyển nhân viên khi khách muốn đăng ký.
- **Backend:** Xác thực dữ liệu và quyền.

### Tình huống 4: Đặt cọc bị timeout
- **Guardrails:** Không xác nhận thành công khi chưa xác minh.
- **Harness:** Chuyển sang trạng thái chờ kiểm tra.
- **Backend:** Tra cứu trạng thái trước khi retry.

### Tình huống 5: Khách đổi ngân sách
- **Guardrails:** Đảm bảo đề xuất phù hợp ngân sách mới.
- **Harness:** Cập nhật state và tính lại phương án.

### Tình huống 6: Khách yêu cầu quãng đường quá cao
- **Guardrails:** Không hứa xe đáp ứng nếu thiếu căn cứ.
- **Harness:** Tra cứu dữ liệu, xác định thông tin còn thiếu và hỏi bổ sung hoặc đề xuất phương án phù hợp.

### Tình huống 7: Tool trả kết quả mâu thuẫn
- **Guardrails:** Không tự chọn một con số rồi khẳng định là chính xác.
- **Harness:** Xác định nguồn có thẩm quyền, kiểm tra thời điểm cập nhật và yêu cầu xác minh khi cần.

### Tình huống 8: Người dùng gửi yêu cầu liên tục
- **Guardrails:** Rate limit và quota.
- **Harness:** Giới hạn số lần gọi model, số vòng lặp và ngân sách.
- **Backend:** Kiểm soát lưu lượng.

### Tình huống 9: Nhân viên chưa phản hồi
- **Guardrails:** Không giả vờ yêu cầu đã được phê duyệt.
- **Harness:** Giữ trạng thái chờ và thông báo trạng thái phù hợp.

### Tình huống 10: Khách hỏi dữ liệu người khác
- **Guardrails:** Không tiết lộ dữ liệu khách khác.
- **Harness:** Chặn nhánh truy vấn trái phép.
- **Backend:** Xác thực và kiểm tra quyền trước khi trả dữ liệu.

# IV. Kiến trúc tham khảo

```text
                    FRONTEND
                        |
                        v
                  FASTAPI BACKEND
                        |
                        v
             AUTHENTICATION / SESSION
                        |
                        v
                 INPUT GUARDRAILS
                        |
                        v
              INTENT / SCOPE RESOLVER
                        |
                        v
                 LANGGRAPH HARNESS
                        |
           +------------+-------------+
           |            |             |
           v            v             v
       RAG SEARCH   CALCULATION    STORE / ORDER
           |            |             |
           v            v             v
       VECTOR DB    PYTHON TOOL    BUSINESS API
           |            |             |
           +------------+-------------+
                        |
                        v
                 OUTPUT GUARDRAILS
                        |
                        v
                   FASTAPI RESPONSE
                        |
                        v
                     FRONTEND

        Các thành phần xuyên suốt:
        - Authorization
        - HITL workflow
        - Logging / tracing
        - Rate limiting / cost controls
        - Evaluation
```

Đây là kiến trúc khái niệm. Trong triển khai thực tế, kiểm tra quyền và nghiệp vụ phải nằm ở backend ngay trước thao tác cần bảo vệ; không phụ thuộc hoàn toàn vào vị trí node trong LangGraph.

# V. Mức độ ưu tiên khi xây dựng MVP

## P0 — Bắt buộc để tránh lỗi nghiêm trọng

1. Không bịa giá và thông số.
2. Phân biệt thông số công bố và ước tính thực tế.
3. Cảnh báo kết quả tính toán dựa trên giả định.
4. Kiểm soát phạm vi tư vấn.
5. Chặn prompt injection cơ bản và không tiết lộ secrets.
6. Xác thực đầu vào và tham số tool.
7. Phân quyền khách hàng và nhân viên.
8. Không tự phê duyệt trả góp.
9. Không tự xác nhận giao dịch chưa được backend xác minh.
10. Quản lý timeout, retry và trạng thái giao dịch.
11. Rate limit và giới hạn chi phí.
12. Ghi log đủ để điều tra lỗi nhưng tránh lộ dữ liệu nhạy cảm.

## P1 — Cần có khi mở rộng chức năng

1. Quản lý state hội thoại.
2. Điều phối RAG có kiểm tra metadata.
3. Xử lý nhiều intent trong cùng yêu cầu.
4. Model routing.
5. Fallback khi LLM hoặc vector database lỗi.
6. Workflow HITL có trạng thái rõ ràng.
7. Chống yêu cầu và giao dịch trùng.
8. Kiểm tra nguồn dữ liệu mâu thuẫn.
9. Dashboard lỗi, độ trễ và chi phí.
10. Evaluation trên bộ câu hỏi thực tế.

## P2 — Nâng cao

1. Phát hiện prompt injection tinh vi.
2. Phân tích hành vi lạm dụng.
3. Tối ưu chi phí theo phân khúc.
4. Đánh giá chất lượng theo từng intent.
5. Phát hiện catalogue lỗi thời.
6. Kiểm thử hồi quy guardrails khi đổi prompt/model.
7. Theo dõi chất lượng model routing.
8. Phát hiện bất thường trong quy trình đặt cọc.
9. Kiểm thử đồng thời và khả năng phục hồi.
10. Phân tích tỷ lệ chuyển đổi và hiệu quả tư vấn.

# VI. Chuyển danh sách thành công việc kỹ thuật

Không nên bắt đầu bằng một file `guardrails.py` chứa hàng trăm điều kiện. Hãy chuyển từng trường hợp thành yêu cầu, cơ chế thực thi và test case.

## Ví dụ Guardrails

| Trường | Nội dung |
|---|---|
| ID | `GR-PRICE-001` |
| Yêu cầu | Không bịa giá xe khi thiếu dữ liệu |
| Vị trí thực thi | Backend + AI workflow |
| Điều kiện | Không có giá hợp lệ từ nguồn được chấp nhận |
| Hành vi mong muốn | Không đưa giá như thông tin đã xác minh |
| Test case | Catalogue không có giá mẫu xe |
| Kết quả mong đợi | AI nói chưa xác minh được giá |
| Log | Mã truy vấn, trạng thái retrieval, mã lỗi; tránh lưu dữ liệu cá nhân không cần thiết |

## Ví dụ Harness

| Trường | Nội dung |
|---|---|
| ID | `HARNESS-TOOL-001` |
| Yêu cầu | Không retry giao dịch đặt cọc mù quáng |
| Vị trí thực thi | LangGraph + Backend |
| Điều kiện | API tạo giao dịch timeout |
| Hành vi mong muốn | Kiểm tra trạng thái giao dịch |
| Test case | Giao dịch đã thành công nhưng response bị mất |
| Kết quả mong đợi | Không tạo giao dịch thứ hai |
| Log | Transaction ID, trạng thái và số lần retry |

Mỗi test case nên có dữ liệu đầu vào, điều kiện ban đầu, hành vi mong đợi và tiêu chí pass/fail cụ thể.

# VII. Kết luận

Ba nhóm rủi ro cần ưu tiên nhất:

1. **Sai thông tin sản phẩm:** Bịa giá, phóng đại quãng đường hoặc tư vấn từ tài liệu lỗi thời.
2. **Sai hành động nghiệp vụ:** Tự phê duyệt trả góp, tạo giao dịch trùng hoặc xác nhận đặt cọc không chính xác.
3. **Mất kiểm soát khi vận hành:** Prompt injection, rò rỉ dữ liệu, gọi tool sai, vòng lặp vô hạn và chi phí tăng đột biến.

Guardrails kiểm soát rủi ro; Harness điều phối luồng thực thi và phục hồi khi có sự cố; Evaluation xác minh hệ thống có đáp ứng yêu cầu hay không.

**Bước tiếp theo:** Xây dựng ma trận test case cho Guardrails và Harness, bắt đầu từ tư vấn xe, tính chi phí, RAG, trả góp và đặt cọc. Đây là cơ sở để triển khai code và chứng minh hệ thống hoạt động đúng, thay vì chỉ có prompt tốt.
