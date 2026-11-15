# 19 — Giới hạn mở nguồn cho AI planner

## Mục tiêu

Planner chỉ nhận nội dung nguồn đã mở và mục lục nguồn chưa mở. Thiếu dữ liệu hoặc kế hoạch chưa chắc không tự động gửi toàn corpus sang ViLao.

## Hợp đồng

1. Lượt đầu dùng context compact hiện hành. `read_ids` và `selected_ids` chỉ được mở khi ID tồn tại; preview chưa được xem là fact.
2. Có tối đa hai lượt mở có mục tiêu sau lượt đầu. Lượt cuối vẫn cần mở ID mới thì trả `none` với trace `expansion_budget_exhausted`, không gắn đáp án từ preview.
3. `related_only|none|out_of_scope` không tự động gọi lại với full corpus. Read ID sai dừng an toàn; tool request sai được validator phía sau xử lý, không kích hoạt full.
4. Trace ghi số lần gọi, record/index/characters, usage và lý do dừng; không có `stage=full` do fallback.
5. Lượt sửa kế hoạch trong `source_recovery` chỉ nhận nội dung nguồn đã mở, dù pool cục bộ vẫn đầy đủ để kiểm ID; không được tái gửi toàn corpus.
6. Các fact được planner chọn từ nguồn đã mở vẫn qua `source_recovery.select` và `validate_scope`. Không đổi Jev, FAQ, Writer hoặc dữ liệu.

## Giới hạn phần 19

Catalog ban đầu và mục lục vẫn có thể lớn; thu gọn bằng shortlist là phần 20. Chi phí/độ đúng live cần đo sau khi được yêu cầu kiểm thử; đây chưa phải nghiệm thu toàn kế hoạch.
