# 22 — Việc triển khai

1. Nối lựa chọn `faq_after_jev` từ trang thử qua server tới `ChatLab`; chỉ bật cùng `require_jev`.
2. Sau Jev, tra FAQ exact/alias bằng bộ kiểm hiện có khi câu độc lập và intent phù hợp; trúng thì trả nguồn, trượt thì chọn nguồn/viết đáp án.
3. Chặn lưu `related_only`; từ chối đọc lại schema 3 `related_only` đã lưu trước đó.
4. Kiểm đường trúng, trượt, phụ thuộc phiên, complaint, bản liên quan cũ, và xác nhận `/api/full` cũ vẫn bỏ FAQ. Ghi bằng chứng thật vào description.
