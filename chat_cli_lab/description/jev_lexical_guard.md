# Jev `unrelated` và guard từ khóa — 2026-10-12

## Vấn đề

Lượt live 50 câu tổng hợp ngoài phạm vi cho kết quả Jev `unrelated` 50/50, confidence 0.86–1.00. Router chỉ từ chối ngay 35 câu; 15 câu còn lại bị chuyển sang nhánh AI vì guard domain khớp chuỗi tiếng Việt bỏ dấu quá rộng. Ví dụ `mua` khớp “mùa”, `gia` khớp “giải”, `phanh` khớp “phần”, còn `goi y` cũng nhận cả yêu cầu gợi ý ngoài chủ đề xe. Kết quả chi tiết trước sửa nằm trong [live_jev_oos_50.jsonl](live_jev_oos_50.jsonl) và [live_jev_oos_50_summary.md](live_jev_oos_50_summary.md).

## Thay đổi

- Bỏ guard regex từng token mơ hồ trong `route_after_faq`.
- Giữ tín hiệu có cấu trúc từ parser: xe đã nhận diện, ý định/trường nhu cầu, ngân sách và kiểu lượt social/profile đã nhận diện.
- Giữ guard cho cụm nhiều từ chỉ rõ ý định xe như “mua xe”, “gợi ý xe”, “xe nào”, “sạc nhanh”, “quãng đường”. Cụm “đi tới đâu” chỉ được giữ nếu phiên đã có ngữ cảnh xe.
- Vì vậy câu “mùa thu”, “giải phương trình”, “phần mở đầu” không bị suy diễn thành từ khóa xe; các câu hỏi xe đã nhận diện vẫn đi tiếp sang AI.

## Kiểm tra

- Regression: bốn câu va chạm từ “mùa thu”, “giải phương trình”, “phần mở đầu”, “gợi ý ngành” đều kết thúc `out_of_scope`, không gọi Vilao/writer.
- Đọc lại 50 quyết định Jev đã lưu từ lượt live trước và áp dụng router mới hoàn toàn offline: 50/50 đi `out_of_scope`.
- Ca đối chứng “Giá Evo bao nhiêu?”, “Ngân sách mua xe tối đa 30 triệu…”, “Tôi muốn mua xe”, “Còn sạc nhanh thì mất bao lâu?” và “đi tới đâu vậy” khi session có xe vẫn đi nhánh AI.
- Test riêng: `test_faq_reuse.py` 34/34, `test_source_answers.py` 14/14, `test_session_turns.py` 6/6, `test_routing.py` 8/8.
- Toàn bộ unittest: 456/456 đạt.
- Không gọi API live trong lượt sửa; 50 kết quả live nêu trên là input lịch sử để replay offline, không phải lần chạy Jev mới.

## Giới hạn

Tập live đo gồm câu ngoài phạm vi tổng hợp. Replay 50/50 chỉ kiểm tra việc router không ghi đè nhãn Jev bởi token mơ hồ; nó không đo tỷ lệ Jev từ chối nhầm câu hỏi về xe. Với Jev `unrelated` đủ confidence và không có tín hiệu xe/nhu cầu do parser nhận diện, ứng dụng sẽ từ chối ngay theo yêu cầu. Nếu Jev gán nhãn sai một câu xe mà parser cũng không nhận ra tín hiệu, câu đó có thể bị từ chối; cần tiếp tục kiểm tra bằng bộ đối chứng in-scope.
