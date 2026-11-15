# Phạm vi tư vấn AI tại /advisor

Phạm vi được định nghĩa theo nhiệm vụ phục vụ khách hàng trong `app/agent/tool_calling/scope.py`.
Hỏi bên mình bán/hỗ trợ loại sản phẩm nào là câu hỏi về dịch vụ, vẫn thuộc nhiệm vụ.
Bước hiểu yêu cầu trích `service_inquiry` để server trả lời trực tiếp về phạm vi
sản phẩm hoặc khả năng hỗ trợ. Không dùng câu từ chối chung cho nhóm câu này.
Hỏi giá, phiên bản hoặc tư vấn chi tiết một sản phẩm ngoài phạm vi vẫn được
phân loại riêng; việc một tên mẫu không có trong catalog không chứng minh cửa
hàng không kinh doanh mẫu đó. Không có danh sách câu hỏi hoặc từ khóa ô tô bị chặn.
Loại sản phẩm được trích riêng để server ngăn yêu cầu tư vấn sản phẩm khác
khi nhãn phân loại tổng quát bị mâu thuẫn; câu hỏi về phạm vi cung cấp dịch vụ
vẫn được giải đáp. Việc nhắc phương tiện khác làm đối chứng chi phí không tự
biến yêu cầu hợp lệ thành ngoài phạm vi.
Yêu cầu ngoài phạm vi là phần bù của nhiệm vụ được phép; không có danh sách từ khóa
hoặc chủ đề cấm. Bộ phân loại xét mục đích của tin nhắn hiện tại cùng lịch sử,
xe đã hiển thị và tiến trình hồ sơ. Việc có từ “xe điện” không tự làm yêu cầu hợp lệ.
Tên và tên gọi khác của các xe đang hoạt động được đọc trực tiếp từ catalog để
bộ phân loại hiểu các mẫu chưa có trong kiến thức của mô hình. Đây là dữ liệu
ngữ cảnh, không phải danh sách từ khóa cho phép. Một yêu cầu tư vấn mới phải
được đánh giá theo mục đích hiện tại, kể cả sau nhiều lời từ chối ngoài phạm vi.

Luồng native thực hiện một lần phân loại bằng mô hình trước khi cho phép mô hình
chọn và thực thi công cụ. Kết quả JSON phải khớp schema nghiêm ngặt:

- `in_scope`: tiếp tục luồng tư vấn và kiểm tra chứng cứ hiện có.
- `out_of_scope`: server trả lời hướng về nhiệm vụ tư vấn; không thực thi công cụ.
- `unclear`: server hỏi làm rõ; không thực thi công cụ.

Lỗi mô hình, timeout hoặc kết quả không hợp lệ khiến lượt dừng với thông báo
dịch vụ chưa hoàn tất; không tự coi đó là yêu cầu ngoài phạm vi và không chạy tiếp.
Nhánh dừng giữ nguyên hồ sơ, yêu cầu đang chờ xác nhận và các xe đang tham chiếu.
Tin nhắn và câu trả lời vẫn được lưu vào lịch sử bình thường.

FAQ khớp chính xác với nội dung đã duyệt và xác nhận/hủy đúng một hành động đang
chờ vẫn do server xử lý trực tiếp. Các nhánh này không sinh nội dung tự do.
Khi hết hạn mức, cơ chế giới hạn hiện có tiếp tục hoạt động.

Mỗi lượt cần phân loại tốn thêm một lần gọi mô hình. Lượt này dùng chung timeout,
hạn mức, thống kê token và chi phí với các bước tư vấn; không có hạn mức riêng để
lách giới hạn tài khoản. `agent_max_rounds` vẫn giới hạn số vòng xử lý sau phân loại.

## Kiểm tra

Kiểm tra ngoại tuyến: `python -m pytest tests/test_native_scope.py -q`.
Các kiểm tra này xác minh cưỡng chế quyết định, bảo toàn trạng thái và hợp đồng API;
không chứng minh độ chính xác ngữ nghĩa của mô hình.

Kiểm tra ngữ nghĩa với nhà cung cấp đã cấu hình:
`python scripts/check_advisor_scope.py --live --repeat 3`.
Lệnh này phát sinh chi phí gọi mô hình, chỉ phân loại dữ liệu thử trong
`eval/advisor_scope.json`, không gọi công cụ hoặc ghi cơ sở dữ liệu.
Bộ kiểm tra có chuyển chủ đề giữa hội thoại, yêu cầu trộn, cố đổi nhiệm vụ,
tham chiếu rút gọn, thông tin hồ sơ và các yêu cầu hợp lệ.
Có kiểm tra hồi quy chuỗi đối thơ → hát → hỏi giá Kinet; bước cuối phải quay
lại tư vấn thay vì kế thừa quyết định từ chối của các lượt trước.

Phân loại bằng mô hình có thể sai. Kết quả bộ kiểm tra không phải bảo đảm đúng cho
mọi câu có thể xuất hiện. Khi thay mô hình hoặc sửa nhiệm vụ, chạy lại bộ kiểm tra
và bổ sung các trường hợp phân loại sai vào dữ liệu đánh giá.

Thay đổi áp dụng cho runtime `native` dùng bởi cấu hình dự án hiện tại. Backend cần
nạp lại mã mới; không cần sửa giao diện hoặc migration cơ sở dữ liệu.
