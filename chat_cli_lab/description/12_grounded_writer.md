# 12 — AI viết đáp án từ chứng cứ

## Nhật ký 2026-10-11

### 1. Đọc và đối chiếu hiện trạng

Đọc WORK_STATUS trước, AGENT/spec/task/description, Task 8 trong PLAN_FAQ_GATE_AI và flowchart I → K. Code hiện có compose(question,evidence) và validate_parts cũ; đường QueryFrame mới chỉ gửi text/source_ids, bỏ điều kiện/status/missing và không đề xuất canonical. Người dùng chỉ yêu cầu phần 12; giữ yêu cầu test riêng từ phần 08.

Dùng skill OpenAI Docs, đối chiếu messages và response content của API hiện có tại [Create chat completion](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create). Giữ transport/model cấu hình sẵn, không đổi SDK/model/API. Không gọi API live trong lượt này.

### 2. Triển khai

- grounded_writer.py: tạo request từ frame đã kiểm và bundle executor; bỏ raw_span, draft canonical, raw message/history/session/source docs; giữ typed conditions/source_id/fact_id/status/missing. Deepcopy chống provider sửa đối tượng gốc. Parser proposal chỉ shape/size, không sở hữu xác minh fact.
- providers.py: compose_grounded một call đề xuất canonical_question và answer_parts. Prompt yêu cầu giữ xe/số/đơn vị/phủ định/điều kiện, không thêm nguồn/chính sách; no_evidence/needs_info chỉ báo thiếu/hỏi; partial giữ cả missing. Canonical riêng tư phải null. Parser không coi yêu cầu prompt là bằng chứng model tuân thủ.
- logic.py: đường QueryFrame gọi grounded writer cả khi không có fact; gộp nhiều ý một call. Ghi called/proposal/usage/error; applied=false và pending_part_13. Hiển thị code evidence/citation, không dùng proposal làm FAQ. Legacy compose còn nguyên cho interpret cũ; part11 vẫn policy code trực tiếp.

Quyết định ranh giới: task12 đầu ra là proposal cho phần13. Không làm trước validator semantic/privacy mới. Vì vậy ngay cả proposal đúng nguồn cũng chưa được áp dụng; việc đã gọi writer không được tính là accepted. Bộ validate_parts cũ không được dùng để giả lập bộ kiểm phần13 trên contract mới.

### 3. Test đầu

```powershell
$env:PYTHONUTF8='1'
& 'C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m unittest discover -s chat_cli_lab/tests -p test_grounded_writer.py -v
```

Kết quả thực: **8/8 OK**, 0.093s. Mock planner/Jev/writer hoặc patch post_json; không gửi request ngoài. Có nguồn/condition trong payload, no_evidence AC không mượn giờ sạc thường, số lạ/mất điều kiện chỉ nằm proposal và không thay fallback, lỗi provider, parser sai/response quá dài, không đưa raw spans/draft vào writer.

### 4. Tự phản biện và kiểm bổ sung

- no_evidence được gọi nhưng needs_info chưa có test runtime: thêm test mua xe chưa ngân sách, status needs_info/missing giữ nguyên.
- Multi cần một call với hai status khác nhau: thêm giá grounded + AC no_evidence; không bỏ thiếu hụt.
- Partial không được chỉ gửi fact: fixture partial giữ missing; kiểm payload deep copy không sửa chứng cứ gốc.
- Writer injected vào offline không được gọi ngoài ý muốn: thêm test skip provider.
- Proposal shape hợp lệ có thể chứa PII/số/nguồn giả: test xác nhận parser chỉ shape, không khẳng định accepted. Chưa kiểm semantic/canonical ở đây; runtime tuyệt đối không áp dụng proposal. Phần13 phải xử lý trước khi cho FAQ/hiển thị.
- Fixture cũ chỉ compose không đủ contract mới: không fallback sang interface thiếu bundle trên đường QueryFrame; cập nhật fixture khi test chung hoặc phần13. Không chạy suite cũ để vượt phạm vi test riêng.

### 5. Test cuối, đối chiếu và dừng

Chạy lại đúng lệnh trên sau test bổ sung: **11/11 OK**, 0.060s. Fingerprint Data v4 trước/sau bằng nhau. Data v4 và .env không sửa; SQLite test :memory:, không viết FAQ thật; không branch/backup/commit/push. `git diff --check` kiểm tracked thay đổi; lab hiện untracked như các phần trước.

Đối chiếu spec/task: request frame+bundle tối thiểu có fact/conditions/source → đạt; canonical+answer_parts proposal → đạt; no_evidence/needs_info prompt và runtime fallback → đạt; trace called tách applied → đạt; test đủ nguồn/mất điều kiện/số lạ/provider error → đạt bằng mock. Chất lượng model thật và tỷ lệ accepted chưa đo, không suy từ called. Bộ kiểm phần13 chưa triển khai và proposal chưa áp dụng.

File: grounded_writer.py, providers.py, logic.py, tests/test_grounded_writer.py, DATA_CONTRACT.md, AGENT.md, spec/task/description 12 và WORK_STATUS.md ở project root. Không chạy test chung/acceptance/live. Hoàn thành phần12, dừng trước phần13.
