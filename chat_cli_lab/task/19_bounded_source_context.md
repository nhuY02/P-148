# Task 19 — Bỏ full-corpus fallback tự động

## Vị trí sửa

- `source_context.py`: bỏ nhánh `stage=full` cho unresolved/invalid read/related_only/none/tool sai/coverage fallback; chỉ mở ID có thật tối đa hai lượt, dừng an toàn khi vượt ngân sách.
- `logic.py`: truyền sang `source_recovery` chỉ các record đã mở, không truyền pool full trong lượt sửa kế hoạch.
- `providers.py`: mô tả `source_context.can_expand`; lượt cuối không yêu cầu ID mới, không coi preview là chứng cứ.
- `jev_faq_lab_server.py`: trace trang thử chỉ hiện số lượt planner/repair, kích thước và usage từng lượt; không in câu hỏi hay toàn corpus.
- `description/19_bounded_source_context.md` và `WORK_STATUS.md`: ghi thay đổi, giới hạn và kiểm chứng thực tế.

## Kiểm khi được yêu cầu

1. Trường hợp `none`, `related_only`, `out_of_scope` không tạo lượt full chỉ vì status.
2. ID chưa mở được mở đúng nguyên văn trước khi chấp nhận direct; yêu cầu mở liên tiếp quá hai lượt trả none có lý do.
3. Read ID sai, tool request sai không gửi full corpus.
4. Repair ID sai không gửi full corpus.
5. Câu có chứng cứ sẵn vẫn chọn nguồn và đi tiếp; so payload/usage của câu ABS, học sinh và giá trước/sau trên dữ liệu tách biệt.

Không tạo bộ test hoặc gọi live trong lượt triển khai nếu người dùng chưa yêu cầu kiểm thử. Không đánh dấu hoàn thành nghiệm thu khi chưa có kiểm chứng cuối.
