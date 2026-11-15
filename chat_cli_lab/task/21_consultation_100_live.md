# Task 21 — Bộ 100 câu tư vấn live

1. Đối chiếu các claim và liên kết trong bộ 100 câu với Data v4; gắn `gap/conditional` cho điều chưa chứng minh.
2. Gửi cả 100 câu qua luồng live Jev → chọn nguồn → Writer, bỏ FAQ, mỗi câu độc lập; lưu đáp án và trace tối thiểu, không lưu bí mật.
3. So ý và chứng cứ với đáp án kỳ vọng. Phân loại lỗi Jev/source/Writer/data gap/provider và tìm nguyên nhân trong code.
4. Sửa nguyên nhân chung theo dữ liệu, không đưa 100 câu benchmark vào runtime.
5. Hỏi lại các ca ảnh hưởng và báo rõ số pass/fail thật, trường hợp chưa xử lý được, usage được trả về (nếu có). Cập nhật `description/21_consultation_100_live.md` và `WORK_STATUS.md`.

## Bổ sung theo phản hồi người dùng: chứng cứ liên quan

6. Tái hiện câu không có fact/xếp hạng trực tiếp nhưng có tài liệu liên quan (ví dụ chống cháy), đồng thời kiểm ca dễ ghép nhầm nguồn.
7. Cho Writer diễn đạt ngắn tài liệu liên quan đã chọn và kiểm chứng, luôn nêu giới hạn kết luận; không đưa đáp án mẫu hay ví dụ chống cháy vào bảng tra runtime. Khi AI chọn `none`, chỉ tìm bổ sung tài liệu cùng chủ đề có nguồn trong Data v4.
8. Hỏi live lại câu chống cháy, một chủ đề an toàn khác và ca đối chứng không liên quan; ghi kết quả thực trong description rồi nạp mã mới vào trang thử.
