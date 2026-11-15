# Theo dõi AI bằng Langfuse

## Trạng thái

Đã tích hợp backend và mục **Admin → Theo dõi AI**. Chưa kích hoạt xuất dữ liệu thật vì người dùng chưa tạo project Langfuse. Không có số liệu minh họa được lưu vào hệ thống. Chưa triển khai production.

## Tạo project và cấu hình backend

1. Đăng ký/đăng nhập Langfuse Cloud, tạo project và vào **Settings → API Keys** để tạo cặp khóa của project.
2. Trong `.env` ở gốc project, đặt các biến dưới đây. Lấy đúng địa chỉ dịch vụ theo vùng của project từ trang cấu hình Langfuse; ví dụ bên dưới là vùng EU.

```dotenv
LANGFUSE_ENABLED=true
LANGFUSE_BASE_URL=https://cloud.langfuse.com
LANGFUSE_PUBLIC_KEY=pk-lf-THAY_BANG_KHOA_PROJECT
LANGFUSE_SECRET_KEY=sk-lf-THAY_BANG_KHOA_PROJECT
```

Không đặt khóa vào frontend, không dùng biến `NEXT_PUBLIC_*`, không commit `.env` và không gửi Secret key vào chat. Code có thể đọc cùng API cho dịch vụ tự triển khai; SDK Python 5.0.2 yêu cầu máy chủ Langfuse v4.59.0 trở lên. Với self-hosted production, dùng HTTPS và chứng chỉ hợp lệ.

3. Từ thư mục gốc, nạp dependency và cấu hình mới:

```bash
docker compose up -d --build --no-deps backend
```

Compose dùng `env_file`: đổi `.env` cần tạo lại container; chỉ `restart` không nạp biến mới. Không cần đổi cấu hình frontend. Với backend chạy trực tiếp bằng Python, cài lại `requirements.txt` trong môi trường backend rồi khởi động lại tiến trình.

4. Đăng nhập admin và mở **Theo dõi AI**. Nếu khóa/địa chỉ đúng sẽ hiện đã kết nối; chưa có lượt chat sẽ hiện trạng thái trống. Gửi một câu hỏi bình thường ở trang Tư vấn AI, chờ vài giây rồi bấm **Tải lại dữ liệu AI**. Không cần thử hồ sơ hoặc thao tác mua hàng.

## Những gì được theo dõi

- Một root observation `advisor.turn` cho mỗi lần xử lý hội thoại, cả runtime native và legacy; bao gồm luồng gọi `process` từ API thường/SSE.
- Observation con cho mỗi lần gọi mô hình native, sinh câu trả lời/phân loại bằng OpenAI ở legacy và thực thi công cụ native/legacy. Retry tạo lượt gọi mô hình riêng. Legacy Jev classifier chưa có observation riêng; số lần gọi được phản ánh trong thống kê lượt nếu runtime có ghi nhận.
- Thời điểm, thời gian, trạng thái lỗi/cảnh báo, request ID ngẫu nhiên để đối chiếu log, số lần gọi mô hình/công cụ/thử lại và token/chi phí đã biết.
- Không gửi câu hỏi, câu trả lời, prompt, lịch sử, tham số/kết quả công cụ, email, số điện thoại, customer/session ID, token đăng nhập hay thông báo/stack ngoại lệ. SDK dùng tracer provider riêng, lọc tên observation và lọc metadata; không tự động bật thư viện auto-instrumentation.
- Token/chi phí của mỗi lượt do backend cung cấp; nếu thiếu usage hoặc đơn giá thì hiển thị **Chưa có**. Không coi số thiếu là 0, không sử dụng đây như hóa đơn thanh toán. Langfuse có thể tự tính chi phí observation mô hình khi nhận diện được model; admin hiện dùng giá trị do backend ghi nhận.

## Phạm vi trang admin

`GET /api/v1/admin/ai-monitoring` yêu cầu admin còn hoạt động. Không token trả 401; customer/staff trả 403. Backend dùng API key để GET `/api/public/v2/observations`, chỉ lấy root `advisor.turn` đúng môi trường, tối đa 50 lượt mới nhất trong 24 giờ. API chỉ trả trường đã cho phép, không proxy payload Langfuse và không gửi khóa xuống trình duyệt.

Chỉ số đếm/lỗi/cảnh báo, thời gian trung bình và chi phí đã biết là thống kê **trên danh sách đang hiển thị**, không phải toàn bộ lịch sử; có nhãn nếu còn trang dữ liệu khác. Có trạng thái đang tải, tắt/chưa cấu hình, chưa có dữ liệu, sai khóa/quyền và không kết nối được. Thời điểm hiển thị giờ Việt Nam. Dữ liệu mất kết nối được xóa, không giữ số cũ gây hiểu nhầm.

## Độ bền và kiểm chứng

- Langfuse tắt hoặc lỗi không đổi kết quả hay chặn luồng chat; xuất observation theo batch, không flush mỗi lượt. Flush/shutdown được thực hiện khi backend dừng bình thường. Dữ liệu theo dõi không phải bản ghi giao dịch và có thể thiếu khi dịch vụ/mạng lỗi hoặc tiến trình bị dừng đột ngột.
- Kiểm tra offline: `python -B -m pytest -q -p no:cacheprovider tests/test_langfuse_observability.py`. Dùng SQLite tách biệt, transport giả và SDK thật xuất vào bộ nhớ; không cần project thật.
- Kiểm tra UI desktop/mobile dùng response fixture trong context riêng, không dùng tài khoản thật. Ảnh `frontend/reports/langfuse-admin-1366.png` và `langfuse-admin-390.png` là minh họa kiểm thử, không phải dữ liệu Langfuse thật.
- Chỉ xác nhận tích hợp end-to-end sau khi cấu hình cặp khóa thật, gửi một lượt chat và thấy lượt đó trong Langfuse cùng trang admin. Bước này hiện còn chờ người dùng tạo project.

Nguồn chính thức: https://langfuse.com/docs/observability/sdk/overview ; https://langfuse.com/docs/observability/sdk/instrumentation ; https://langfuse.com/docs/api-and-data-platform/features/observations-api
