# 15 — Kiểm kê FAQ cũ và chuyển đổi an toàn

**Trạng thái:** Hoàn thành phần15 ngày 2026-10-11; test riêng9/9 OK. Kiểm kê thật10/10 mục legacy bị chặn, DB không đổi; không tự migrate.
**Nguồn:** [Kế hoạch luồng](../PLAN_FAQ_GATE_AI.md) (Task 9), [giải thích flowchart](../report_faq.md).
**Mục tiêu:** Rà các mục SQLite cũ trước khi cho luồng mới dùng lại; giữ dữ liệu trên đĩa.
**Đầu ra:** Danh sách mục cũ đủ/không đủ điều kiện tái sử dụng và cách chuyển schema có kiểm.
**Phụ thuộc:** 01_data_contract, 14_faq_storage.

**Chi tiết:** [task](../task/15_legacy_faq.md) · **Log khi thực hiện:** [description](../description/15_legacy_faq.md)
