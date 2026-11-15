# 14 — Lưu FAQ mới an toàn

**Writer/alias bổ sung 2026-10-11:** FAQ lưu câu chuẩn và lời AI viết lại đã kiểm cùng proof gắn source/tool replay; original_question/scope giữ key ổn định. Raw/canonical alias share answer,32/FAQ/TTL30ngày không dùng; tự cleanup, không nhân bản evidence. Same evidence/scope update giữ alias hợp lệ, đổi nguồn thì clear; clause literal/xóa mọi alias của bản trước là lịch sử. [Log/test](../description/17_natural_writer.md).

**Điều chỉnh mới nhất được người dùng duyệt:** production source schema3 lưu ngay Q&A public đã kiểm, gồm nhiều chứng cứ và cảnh báo liên quan; im lặng vẫn lưu với user_confirmed=false. Cache tính giá/so sánh public phải replay phép tính và giữ điều kiện, đổi scope không hit. Câu ngân sách chung không gắn hồ sơ có thể cache theo exact question + scope; thu nhập/PII/phiên riêng không lưu chung. Reject → disputed → AI sửa → kiểm chứng → cập nhật, FAQ hit trước Vilao. Các điều khoản event/không cache mọi tham số bên dưới là lịch sử schema2. Bằng chứng/giới hạn xem description/17_faq_reuse.md.

**Trạng thái:** Hoàn thành phần14 ngày 2026-10-11; test riêng 13/13 OK, mock/offline/SQLite tạm. Giới hạn admission và API chưa kiểm ở log.
**Nguồn:** [Kế hoạch luồng](../PLAN_FAQ_GATE_AI.md) (Task 9), [giải thích flowchart](../report_faq.md).
**Mục tiêu:** Chỉ lưu Q&A công khai, đã kiểm, dùng lại được; giữ TTL và file xem FAQ.
**Đầu ra:** Schema/key FAQ mới và chính sách không lưu kết quả theo tham số.
**Phụ thuộc:** 05_faq_hit_validation, 13_answer_validation.

**Chi tiết:** [task](../task/14_faq_storage.md) · **Log khi thực hiện:** [description](../description/14_faq_storage.md)


## Điều chỉnh theo yêu cầu người dùng 2026-10-11

Thay chính sách tự lưu ngay bằng ứng viên trong phiên. Lưu/cập nhật khi accept tự nhiên được AI xác định, chuyển câu hỏi hoặc thoát phiên; không phản hồi không có nghĩa hài lòng. Kiểm nguồn hiện tại, replay và validator vẫn bắt buộc. FAQ bị chê thành disputed, chạy AI lại với câu gốc/phản hồi; bản thay thế phải được kiểm chứng, transaction thay cả câu hỏi/đáp án. Không có câu hỏi feedback mẫu; other tiếp tục planner. Xem description/16_feedback_faq.md,24test mới và kết quả cuối283/283 +62/62.
