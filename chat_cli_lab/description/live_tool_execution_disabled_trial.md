# Tắt thực thi tool trong CLI live để thử AI source path

Ngày: 2026-10-12

## Mục tiêu

Tạm thời không chạy ba tool Tool 18 (`compare_vehicles`, `calculate_operating_cost`, `calculate_installment`) từ CLI live. Câu hỏi vẫn được AI chọn chứng cứ trong catalog/tài liệu P-148 và viết lời đáp dựa trên phần chứng cứ đã mở.

## Thay đổi

- `main.py` tạo ChatLab với `tools_enabled=False` ở chế độ live. Chế độ offline và các test/tool module giữ đường hiện có.
- `logic.py` không gửi tool contract, capability hoặc input references cho AI khi tool đang tắt; mọi đề xuất tool bị chặn trước executor. Có safety fallback cho planner legacy. Trace hiển thị `tool_execution.enabled=false` và số request bị bỏ qua.
- `providers.py` bỏ các chỉ dẫn bắt buộc tạo ToolRequest khỏi prompt live khi tạm tắt, và hướng AI chọn nguồn/đưa giới hạn khi nguồn không có kết quả.
- `source_context.py` loại tool requests còn sót từ phản hồi AI; nếu không có chứng cứ được chọn thì tiếp tục mở rộng nguồn theo fallback hiện có.
- Thêm test cho prompt tắt tool, suppression và tiếp tục source selection/writer.

## Kiểm chứng

- `python -m py_compile main.py logic.py providers.py source_context.py tests/test_source_context.py tests/test_tool_answers.py`: đạt.
- `python -m unittest discover -s tests -p test_source_context.py`: 17/17 đạt.
- `python -m unittest discover -s tests -p test_tool_answers.py`: 40/40 đạt.
- `python -m unittest discover -s tests -p test_*.py`: 524/524 đạt.
- `python -m unittest discover -s acceptance -p test_*.py`: 62/62 đạt.
- `git diff --check` trên các file thay đổi trong lượt này: đạt; chỉ có cảnh báo chuẩn hóa LF/CRLF trên Windows.
- Không chạy API live; FAQ thật, Data v4 và `.env` không bị sửa.

## Giới hạn và bước tiếp theo

AI vẫn chỉ được trả lời theo chứng cứ P-148 đã cấp. Khi câu hỏi cần phép tính nhưng nguồn không chứa sẵn kết quả, AI phải nói rõ thiếu chứng cứ/giới hạn thay vì tự tạo con số; lúc này tool calculator không chạy. Đóng/mở lại CLI live để nạp thay đổi. Khi người dùng muốn tích hợp tool lại, bật `tools_enabled=True` tại điểm khởi tạo CLI và bỏ chỉ dẫn tạm tắt ở provider, rồi chạy lại test.
