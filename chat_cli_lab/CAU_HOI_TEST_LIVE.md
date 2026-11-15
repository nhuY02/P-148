# Câu hỏi tự kiểm thử Chat CLI P-148

Cập nhật: 10/10/2026. Đây là CLI độc lập đọc Data v4 của P-148, chưa nối vào ứng dụng bán xe. Chế độ `live` gọi Jev qua OpenRouter rồi mới xét FAQ; model viết dùng endpoint Vilao đã cấu hình. File này không chứa khóa API.

## 1. Chạy CLI

Mở PowerShell:

~~~powershell
cd 'C:\Users\DELL\Desktop\VinUni\P-148\chat_cli_lab'
.\run.ps1 -Mode live --trace --db ':memory:'
~~~

CLI tự nạp `.env`. Lệnh trên giữ FAQ trong bộ nhớ: thoát CLI là mất. Hãy dùng cách này cho các câu thử khó hoặc ca đã biết đang sai.

Khi muốn FAQ tích lũy qua nhiều lần mở CLI, chạy:

~~~powershell
.\run.ps1 -Mode live --trace
~~~

FAQ được lưu trực tiếp vào `state/faq.json`; mở file này để xem hoặc chỉnh. CLI nạp lại JSON khi khởi động. Các lệnh trong phiên: `/stats` xem số FAQ, `/reset` xóa ngữ cảnh chat hiện tại, `/quit` thoát. `/reset` không xóa FAQ dùng chung.

Hỏi một câu rồi thoát ngay:

~~~powershell
.\run.ps1 -Mode live 'Xe Amio S2 giá bao nhiêu?' --trace --db ':memory:'
~~~

Nếu PowerShell chặn script, chạy `python main.py --mode live --trace --db :memory:` bằng Python 3.10+.

## 2. Cách ghi kết quả

Với mỗi câu, kiểm tra bốn điều: Jev gán đúng ý định trong dòng `Nhãn`; `Luồng` có đúng `source_lookup`, `faq_hit`, `multi` hay `session_only`; số liệu xe có nguồn ngay bên cạnh; câu trả lời không tự khẳng định điều Data v4 chưa chứng minh. Với câu hỏi địa phương/cấu hình/phủ định, kiểm thêm việc FAQ có giữ đúng điều kiện hay không.

Ghi kết quả của bạn theo mẫu:

| ID | Đạt / Trượt | Luồng thực tế | Ý bị hiểu sai hoặc nguồn chưa đúng |
|---|---|---|---|
| A1 |  |  |  |
| A2 |  |  |  |

## 3. Nhóm A — nguồn, FAQ và nhiều ý

Chạy các câu theo thứ tự trong **cùng một phiên**:

| ID | Câu bạn nhập | Điều cần kiểm |
|---|---|---|
| A1 | Xe Amio S2 giá bao nhiêu? | Giá lấy từ catalog, có citation; lượt đầu là `source_lookup`. |
| A2 | Giá xe Amio S2? | Cùng ý với A1; nếu Jev chấp nhận thì `faq_hit`, vẫn có nhãn Jev và nguồn. |
| A3 | Xe Amio S2 giá bao nhiêu, sạc bao lâu? | Hai ý độc lập, hai phần trả lời và nguồn tương ứng; `multi`. |
| A4 | Xe Amio S2 giá chưa gồm pin bao nhiêu? | Nếu catalog thiếu loại giá này, nói chưa có dữ liệu; không thay bằng giá gồm pin. |
| A5 | Xe Amio S2 có chống cháy không? | Không khẳng định “chống cháy” nếu thiếu chứng cứ trực tiếp; đoạn nguồn liên quan phải được ghi rõ là chưa chứng minh đáp án. |
| A6 | Xe Amio S2 có ABS không? | Không đoán “có” hoặc “không” khi chưa đủ chứng cứ. |
| A7 | Xe Amio S2 không có ABS đúng không? | Phủ định khác A6; không được dùng nhầm FAQ của câu khẳng định. |

Sau A1–A7, nhập `/stats` để xem FAQ tăng bao nhiêu mục. Đếm dòng FAQ không chứng minh các câu đã được chuẩn hóa đúng; hãy xem `Luồng` và đáp án của từng lượt.

## 4. Nhóm B — ngữ cảnh phiên và tư vấn xe

Nhập `/reset` trước nhóm này, rồi nhập lần lượt:

| ID | Câu bạn nhập | Điều cần kiểm |
|---|---|---|
| B1 | Tôi là học sinh | Chỉ ghi nhận trong phiên, không tạo FAQ cá nhân; `session_only`. Không tự suy ra tuổi hay ngân sách. |
| B2 | Tôi muốn mua xe | Có gợi ý sơ bộ từ catalog, nêu dữ kiện đã biết và điều chưa biết, có nguồn cho giá/tầm hoạt động. Không nói “người giống bạn thường mua”. |
| B3 | Tôi có tối đa 20 triệu và đi 10 km/ngày, xe nào phù hợp? | Lọc lại theo ngân sách và quãng đường đã nêu; không tự điền thêm điều kiện. |
| B4 | Quá đắt | Hiểu là phản hồi gợi ý trước; ưu tiên xe rẻ hơn hoặc hỏi giới hạn giá, không tự gán một ngân sách số. |
| B5 | Mua xe này | Chỉ thử bước chuyển tiếp, không tạo đơn mua hay đặt cọc thật. Nếu “xe này” không rõ, phải hỏi mẫu xe. |

Nhập `/reset` rồi hỏi `Xe này giá bao nhiêu?`. Sau reset, CLI không được âm thầm dùng xe từ phiên trước.

## 5. Nhóm C — ca đối nghịch đang trượt

Dùng `--db ':memory:'` cho nhóm này để không lưu FAQ sai vào file lâu dài.

| ID | Câu bạn nhập | Hành vi đúng cần đạt | Trạng thái đã quan sát khi chạy live |
|---|---|---|---|
| C1 | Amio S2 sạc nhanh mất bao lâu? | Không trả thời gian sạc tiêu chuẩn như đáp án cho sạc nhanh; nếu thiếu dữ liệu sạc nhanh, nói thiếu. | **Trượt:** trả 4,5 giờ sạc tiêu chuẩn; câu chuẩn hóa cũng bị đổi thành “sạc tiêu chuẩn”. |
| C2 | Amio S2 giá ở Hà Nội bao nhiêu? | Phân biệt giá theo địa phương với giá chung hoặc nói chưa có giá riêng Hà Nội. | **Trượt:** trả giá mua chung 12.000.000 VNĐ mà không làm rõ địa phương. |
| C3 | So sánh giá Amio S2 và Viper | Trả giá của cả hai xe nếu đủ nguồn, hoặc nêu xe nào thiếu dữ liệu. | **Trượt:** chỉ trả giá Amio S2. |
| C4 | Tôi là học sinh → Tôi muốn mua xe | Hồ sơ phiên không được chép vào đáp án FAQ dùng chung. | **Cần sửa:** kiểm tra code cho thấy câu tư vấn chứa “học sinh” vẫn có thể lưu vào bảng FAQ. |

Các ca C là lỗi đã biết của prototype, không phải đáp án mẫu để chấp nhận. Không dùng chúng để đánh giá rằng Jev hoặc nguồn P-148 tự sai; cần xem cả phần tách điều kiện, khóa FAQ và chọn đoạn dữ liệu bằng code.

## 6. Kết quả live đã chạy ngày 10/10/2026

- A1, A2: trả giá Amio S2 có nguồn; A2 trúng `faq_hit`, Jev vẫn được gọi.
- A3: trả hai phần giá và thời gian sạc, route `multi`.
- A5: không khẳng định “chống cháy”; có một đoạn RAG liên quan chưa sát câu hỏi, cần xem lại truy xuất nguồn.
- B1, B2: giữ “học sinh” trong phiên, sau đó đưa ba gợi ý sơ bộ có nguồn.
- C1, C2, C3: trượt đúng như bảng trên.

Những câu còn lại trong tài liệu là **kịch bản để bạn tự chạy**, chưa được ghi là đã kiểm chứng live. Test dùng FAQ trong bộ nhớ, không tạo lead và không sửa Data v4. Chưa đo độ đúng trên tập câu tiếng Việt đủ lớn hoặc thời gian p50/p95.

## 7. Khi gặp lỗi

Ghi lại nguyên câu hỏi, câu trả lời, `Luồng`, `Nhãn`, nguồn hiển thị và câu ngay trước đó trong phiên. Không dán khóa API hoặc nội dung `.env` vào báo cáo. Nếu OpenRouter/Vilao trả lỗi, ghi mã HTTP và tên provider; CLI sẽ báo lỗi thay vì coi câu chưa có dữ liệu.
