# 05 — Kiểm FAQ hit trước khi trả

**Trạng thái:** Đã thực hiện; lệnh và kết quả thật ở [nhật ký](../description/05_faq_hit_validation.md). Nội dung dưới đây là yêu cầu task.
**Nguồn:** [PLAN_FAQ_GATE_AI.md](../PLAN_FAQ_GATE_AI.md) (Task 3), [report_faq.md](../report_faq.md).
**Phụ thuộc:** 03_faq_candidates, 04_jev_decision.

**Nút flowchart:** C → D → H hoặc FAQ miss.
**File dự kiến khi triển khai:** logic.py, storage.py hoặc module validator, test FAQ hit. Đối chiếu code thực tế trước khi sửa.

## Quy trình thực hiện và ghi log

- Trước khi làm: đọc WORK_STATUS.md, kiểm code hiện tại và xác định test liên quan; chỉ thực hiện phần này trong lượt.
- Giữ Data v4 chỉ đọc; không tạo nhánh/backup hoặc thay dữ liệu nguồn khi không có yêu cầu. Chỉ gửi câu có thông tin cá nhân tới API live khi có phép tương ứng.
- Trong file description cùng tên, ghi theo thời gian: bước đã làm, cách làm, file đã sửa, lệnh test, kết quả thực tế, lỗi còn lại và bước tiếp theo. Cập nhật WORK_STATUS.md ngay sau phần quan trọng.
- Hoàn thành phần này thì báo kết quả và dừng để người dùng xem trước khi chuyển phần tiếp theo.

## Nội dung cần làm

- Kiểm key Jev chọn thuộc shortlist và relevance không mâu thuẫn; kiểm confidence theo ngưỡng đo được.
- Kiểm cùng xe, loại giá, pin, vùng, phủ định, số, toán tử và đơn vị; đầu vào mơ hồ không được hit.
- Kiểm TTL, trạng thái grounded, source ID và fingerprint Data v4; mục cũ chưa xác nhận an toàn không được hit.
- Khi trượt, ghi lý do và chuyển phần 06, không trả answer đã cache.

## Luồng của phần này

FAQDecision.selected_key → đối chiếu câu/metadata/nguồn → valid: trả FAQ; invalid: FAQ miss.

## Ví dụ mục tiêu (chưa phải kết quả chạy)

- FAQ “giá Evo gồm pin” không trả cho “giá Evo chưa gồm pin”.
- FAQ về 20 km/h không trả cho câu “dưới 20 km/h” hoặc “−20 km/h” còn mơ hồ.

## Kiểm chứng khi triển khai

- Test theo từng điều kiện sai và một ca đúng hoàn toàn; đúng thì không gọi AI viết.
- Thay fingerprint hoặc để FAQ hết hạn phải dẫn tới miss, không có hit chỉ vì Jev tự tin.

**Hoàn thành khi:** FAQ chỉ được tái sử dụng khi cả Jev và code đều cho phép.
# Bổ sung đã thực hiện 2026-10-11

Kiểm alias gắn canonical_key/scope/payload hash và nguyên nguồn; exact wording vẫn dùng kiểm hiện hành. Test paraphrase, khác nghĩa, scope, disputed/expiry/tamper, restart/export và race sau review; giữ schema2 không có fallback mới. Test cuối và các lượt live xem [log](../description/17_faq_equivalence.md).
