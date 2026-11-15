Bạn nói đúng. Tôi đã nhầm **“gửi lead tư vấn”** với **“đăng ký nguyện vọng trả góp/đặt cọc rồi chuyển hồ sơ cho nhân viên”**. Luồng thứ hai hiện chưa được thể hiện đầy đủ trên UI.

## Trang và mã nguồn hiện có

| Trang | Route | Mã nguồn | Thực tế đang làm |
|---|---|---|---|
| Ước tính trả góp | `/installment` | [InstallmentView.tsx:9](E:/P-148/frontend/src/features/purchase/InstallmentView.tsx:9) | Tính khoản trả hàng tháng. Nếu đã chọn xe và đăng nhập, người dùng có thể gửi tên, số điện thoại và giả định tính toán thành yêu cầu `installment` tại [dòng 35–48](E:/P-148/frontend/src/features/purchase/InstallmentView.tsx:35). Nút hiện ghi “Gửi yêu cầu để nhân viên tư vấn”. |
| Liên hệ mua xe | `/deposit` | [DepositView.tsx:19](E:/P-148/frontend/src/features/purchase/DepositView.tsx:19) | Chọn xe, điểm bán và thông tin liên hệ; gửi `kind="purchase_advice"`, `amount_vnd=0` tại [dòng 74–85](E:/P-148/frontend/src/features/purchase/DepositView.tsx:74). Đây là yêu cầu tư vấn mua xe, không phải yêu cầu trả góp hay đặt cọc. |
| Hàng đợi nhân viên | `/staff` | [EmployeeWorkbench.tsx:10](E:/P-148/frontend/src/features/employee/EmployeeWorkbench.tsx:10) | Nhân viên tải hàng đợi và có thể duyệt, yêu cầu bổ sung hoặc từ chối ở [dòng 17–32, 39–41](E:/P-148/frontend/src/features/employee/EmployeeWorkbench.tsx:17). UI hiện chỉ phân loại rõ “Trả góp”; các loại khác đều hiện thành “Tư vấn mua xe”. |
| Lưu yêu cầu | API backend | [leads_routes.py:81](E:/P-148/app/api/leads_routes.py:81) | API tạo lead đặt trạng thái ban đầu `pending_review` tại [dòng 121–159](E:/P-148/app/api/leads_routes.py:121), nhưng là API dùng chung chứ chưa phải quy trình hồ sơ trả góp/đặt cọc hoàn chỉnh. |
| Nơi xem kết quả xử lý | `/history` | [HistoryView.tsx](E:/P-148/frontend/src/features/history/HistoryView.tsx) | Hiển thị lịch sử yêu cầu và trạng thái hiện tại. |

Nói cụ thể: **có lead trả góp gửi được từ trang ước tính**, nhưng UI chưa có một luồng đăng ký nguyện vọng tài chính riêng, chưa thu thông tin phù hợp để nhân viên xem xét, và không có quy trình đặt cọc. API có thể nhận loại `deposit`, nhưng form `/deposit` không tạo loại đó; giao diện nhân viên hiện cũng sẽ hiển thị loại này như “Tư vấn mua xe”.

## Luồng mô phỏng phù hợp với yêu cầu của bạn

Nên có một luồng riêng, chẳng hạn **“Đăng ký trả góp / đặt cọc”**, được mở từ trang chi tiết xe. Luồng có thể đi qua các bước:

1. **Chọn xe và nhu cầu:** chọn “Muốn trả góp” hoặc “Muốn đặt cọc”.
2. **Nhập phương án dự kiến:**
   - Trả góp: giá xe tham khảo, khoản trả trước mong muốn, kỳ hạn dự kiến.
   - Đặt cọc: số tiền muốn đặt cọc; hiển thị rõ đây là đề xuất, chưa thu tiền.
3. **Thông tin sơ bộ để nhân viên xem xét:** nghề nghiệp/loại việc làm, khoảng thu nhập hàng tháng, khoản trả góp mong muốn hoặc khả năng trả hàng tháng. Chỉ hỏi các trường thật sự cần cho bước xem xét sơ bộ.
4. **Thông tin liên hệ và xác nhận:** nêu dữ liệu nào sẽ được gửi, mục đích dùng để nào, và yêu cầu xác nhận trước khi gửi.
5. Bấm **“Chuyển cho nhân viên”**: tạo yêu cầu `pending_review`, kèm loại nhu cầu rõ ràng và các giả định khách đã nhập.
6. **Nhân viên xem và phản hồi:** trên `/staff`, thấy riêng loại yêu cầu, xe, phương án và thông tin sơ bộ; có thể chọn “Đồng ý sơ bộ”, “Cần bổ sung”, hoặc “Từ chối”.
7. **Khách nhận kết quả:** trạng thái hiển thị trong `/history`; có thể bổ sung thông báo trong website/email tùy phạm vi mô phỏng.

Phần này chỉ nên mô phỏng **xét duyệt sơ bộ của nhân viên**, không ghi là đã được ngân hàng duyệt vay. Với đặt cọc, nếu chưa có cổng thanh toán và điều khoản hoàn/hủy, nút gửi chỉ nên tạo **yêu cầu đặt cọc để nhân viên xác nhận**, tuyệt đối không làm người dùng tưởng là tiền đã được thu.

## Giấy tờ và bảo vệ dữ liệu trong bản mô phỏng

Bước chuyển cho nhân viên chưa cần tải CCCD hay sao kê. Có thể dùng khoảng thu nhập và thông tin nghề nghiệp do người dùng tự khai để nhân viên **đánh giá sơ bộ**. Nếu muốn minh họa bước giấy tờ, dùng checklist hoặc trạng thái giả lập như “Chưa cung cấp / Đã tiếp nhận mô phỏng”, không yêu cầu người dùng tải giấy tờ thật. Hồ sơ thật và danh sách giấy tờ phải theo quy trình của đơn vị cho vay.

Cần nói rõ một điểm: nếu nhân viên phải gọi lại thì hệ thống cần có cách giữ hoặc chuyển thông tin liên hệ. Code hiện tại đang lưu họ tên, số điện thoại vào `LeadRow` trong cơ sở dữ liệu tại [persistence.py:124](E:/P-148/app/persistence.py:124). Vì vậy, mã hóa hay băm không biến dữ liệu đó thành “không lưu”. Nếu bản mô phỏng dùng dữ liệu thật, cần giới hạn dữ liệu thu thập, quyền xem, thời gian lưu và xóa; không đưa thông tin này vào LLM hoặc log. Có thể không lưu ảnh giấy tờ bằng cách chỉ mô phỏng checklist.

Điều này cũng khớp với giới hạn hiện ghi trong [product-vision.md](E:/P-148/frontend/specs/product-vision.md): MVP không cọc/thanh toán thật, không tự duyệt tín dụng và không thu CCCD. Tức là **mô phỏng quy trình HITL được**, nhưng cần giữ ranh giới giữa “nhân viên xem xét sơ bộ” và “duyệt tín dụng/thu tiền thật”. Luật Bảo vệ dữ liệu cá nhân hiện có hiệu lực từ 01/01/2026; thiết kế thu thập dữ liệu nên nêu rõ mục đích, sự đồng ý và quyền xử lý dữ liệu của người dùng. [Luật 91/2025/QH15](https://vanban.chinhphu.vn/?classid=1&docid=214590&pageid=27160&typegroup=), [Nghị định 356/2025/NĐ-CP](https://vanban.chinhphu.vn/?docid=216387&pageid=27160&typegroupid=4).

**Kết luận:** hiện bạn mới thấy đúng hai thứ bạn mô tả: công cụ ước tính và form liên hệ tư vấn. Quy trình “chọn phương án trả góp/đặt cọc → nhập thông tin sơ bộ → chuyển nhân viên → nhân viên phản hồi → khách xem kết quả” **chưa có thành luồng UI hoàn chỉnh**.
