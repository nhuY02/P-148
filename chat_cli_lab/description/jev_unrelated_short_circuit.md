# Jev confirmed out-of-scope short-circuit — 2026-10-11

## Mục tiêu
Khi Jev trả `unrelated` với confidence đạt `P148_JEV_RELEVANCE_MIN_CONFIDENCE` (mặc định 0.8), kết thúc ngay với thông báo ngoài phạm vi, không gọi Vilao. Câu có tín hiệu xe/nhu cầu liên quan và câu Jev confidence thấp vẫn qua AI.

## Phát hiện
`route_after_faq()` đã phân biệt `clear_unrelated`, nhưng production live gọi `plan_sources()` trước khi nhánh trả `out_of_scope` được kiểm tra. Benchmark live 500 câu trước đó ghi nhận 25/25 câu ngoài phạm vi vẫn gọi Vilao. Test cũ `test_routing.py` dùng adapter tương thích, không bắt thứ tự này trong runtime production.

## Thay đổi
- `logic.py`: sau khi xác thực Jev selection/replay, nếu không có FAQ hit và router xác nhận `out_of_scope`, trả quyết định ngay trước AI equivalence/source planner. Thêm guard trước `plan_sources()` như lớp bảo vệ thứ hai.
- Tín hiệu domain bảo vệ cả `session_kind()` (chào hỏi/profile) và cách hỏi quãng đường như “đi tới đâu”, “đi được bao xa”, “tầm hoạt động”, để không từ chối những lượt liên quan hoặc hội thoại đã hỗ trợ.
- `tests/test_faq_reuse.py`: thêm test runtime production xác nhận câu OOS không gọi source planner/writer; confidence thấp và câu nêu mẫu xe vẫn đi AI.

## Test và tự phản biện
- Test mới/nhóm `test_faq_reuse.py`: 30/30 đạt.
- `test_session_turns.py`: 6/6 đạt; `test_source_answers.py`: 14/14 đạt.
- Toàn suite, chạy sau thay đổi cuối: `python -m unittest discover -s tests -p 'test_*.py'` — 452/452 đạt.
- Các lượt suite trước đó phát hiện 5 regression: greetings bị từ chối và câu “đi tới đâu vậy” mất đường AI. Bổ sung nhận diện social/session cùng cue quãng đường; chạy lại các nhóm tương ứng đạt, sau đó suite cuối đạt.
- `git diff --check` không báo whitespace error.

## Giới hạn
Không gọi API live trong lượt này. Kết quả kiểm tra chứng minh thứ tự/nhánh runtime bằng provider stub; chưa xác nhận Jev live sẽ gán `unrelated` chính xác cho mọi câu ngoài phạm vi. Dấu hiệu domain theo parser/phrase vẫn là lớp bảo vệ bổ sung, không thay thế đánh giá Jev.

## Bước tiếp theo
Chạy CLI live bằng một câu rõ ngoài phạm vi (ví dụ “Thủ đô Nhật Bản là gì?”) và xác nhận route `out_of_scope`, trace `clear_unrelated`, `Model viết: called=false`.
