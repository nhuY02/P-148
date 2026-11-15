# Live — đồng bộ ngữ cảnh xe

- Scope kiểm được: 4/4.
- Calls: Jev 4; Vilao 12.
- Methods: `{"decide": 4, "plan_sources": 4, "compose_grounded": 4, "verify_rewrite": 4}`.
- Chuỗi mở đầu gây lỗi chứng cứ là provider giả có kiểm soát; câu nối dùng Jev/Vilao thật.
- Câu hỏi và ngữ cảnh đều tổng hợp; không nạp FAQ thật, không ghi session, FAQ chỉ RAM.
- JSONL có kết quả context/source/writer từng ca; không lưu raw provider response hoặc credentials.
