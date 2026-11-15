# Jev chọn FAQ: bỏ lượt AI tương đương thừa

Ngày: 2026-10-11

## Vấn đề

Log live 500 câu cho thấy có 38 lần Jev trả key được chấp nhận. Với nhiều câu, FAQ schema3 bị `validate_hit` từ chối chỉ vì câu hiện tại khác nguyên văn câu gốc (`source_answer_revalidation: request wording/scope requires AI assessment`). Luồng sau đó gọi thêm AI để xác nhận tương đương, rồi mới replay cùng câu trả lời hoặc gọi source planner. Việc này gây thêm độ trễ/token dù Jev đã chọn FAQ.

## Thay đổi

- Khi Jev có key được chấp nhận, thử replay FAQ bằng `replay_jev_selection` trước khi gọi AI equivalence.
- Chỉ cho qua với FAQ schema3 có đáp án nguồn trực tiếp; `eligible()` kiểm tra request công khai, cùng scope, cùng số liệu, không dùng tool; `validate_hit()` replay lại nguồn/fingerprint.
- Kết quả chỉ áp dụng cho lượt hiện tại. Không tạo alias mới từ một lựa chọn Jev.
- Nếu key không tồn tại, FAQ hết hạn/đổi nguồn, scope hoặc số liệu khác, tiếp tục AI source planner để xử lý đúng yêu cầu. Không gọi AI equivalence lần nữa sau khi Jev đã chọn key.
- Thêm trace `faq_validation.reason=jev_selected_scope_replay` để CLI cho biết đã đi đường này.

## Kiểm tra

- Test riêng: `python -m unittest test_faq_equivalence -v` — 24/24 đạt.
- Hai nhóm liên quan: `python -m unittest test_faq_reuse test_natural_writer` — 58/58 đạt.
- Test cuối toàn bộ: đặt `TEMP` và `TMP` vào `chat_cli_lab/tests`, chạy `python -m unittest discover -s tests -p 'test_*.py'` — 449/449 đạt.
- Một lượt full suite trước đó gặp lỗi quyền Windows khi Python dùng thư mục Temp mặc định của sandbox; đặt temp trong project đã xử lý môi trường test, không sửa logic lưu dữ liệu.
- Không gọi API live trong lượt sửa này. Không đụng FAQ thật hoặc Data v4.

## Tự phản biện và giới hạn

- Nếu Jev chọn nhầm một FAQ nhưng scope/numeric vẫn trùng, đường này dựa vào lựa chọn của Jev để dùng câu trả lời một lượt. Các prompt/candidate contract và ngưỡng Jev hiện hành vẫn là lớp đánh giá ngữ nghĩa; code độc lập bảo đảm nguồn và điều kiện còn hợp lệ.
- Lựa chọn không tạo alias nên câu hỏi sau vẫn qua Jev. Alias chỉ được tạo bởi quy trình AI tương đương riêng đã kiểm chứng.
- Câu có điều kiện khác hoặc không đủ chứng cứ vẫn gọi AI source planner. Đây là xử lý cần thiết để không tái dùng câu trả lời sai phạm vi.

## File

- `logic.py`
- `faq_equivalence.py`
- `tests/test_faq_equivalence.py`
- `tests/test_faq_reuse.py`
- `tests/test_natural_writer.py`
- `description/jev_selected_faq_fast_path.md`
- `../WORK_STATUS.md`
