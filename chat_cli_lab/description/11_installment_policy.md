# 11 — Tư vấn trả góp theo dữ liệu đã xác minh

## Nhật ký 2026-10-11

### 1. Đọc trạng thái và kiểm kê

Đọc WORK_STATUS trước, kiểm code và AGENT/spec/task, kế hoạch Task 7 và flowchart. Làm riêng phần 11; giữ yêu cầu chỉ test riêng từ phần 08. Không chạy test chung/acceptance/live.

`data_v4/policies/policies.json` không có installment_loan. Tìm từ khóa trả góp/lãi/kỳ hạn/phí trong JSON/JSONL/Markdown và archive: `sources/raw_evidence_archive.json:2133` có chương trình Feliz 2025 từ 06/01/2026, giảm giá 6% hoặc hỗ trợ lãi 6%/năm trong 2 năm. Các trích đoạn Evo Grand Lite/Evo Lite Neo chỉ nói hỗ trợ đối tác tài chính. Không đủ lãi hợp đồng, phí, kỳ hạn/công thức/phạm vi hợp đồng vay. Không lấy hỗ trợ 6% làm lãi vay, không thêm dữ liệu giả production.

### 2. Triển khai

- installment.py: kiểm đủ sáu trường typed có nguồn, ngày hiệu lực và phạm vi xe/giá/vùng; chặn hợp đồng thiếu/hết hạn/không rõ/nhiều bộ áp dụng. Chỉ hỗ trợ chia gốc đều không lãi/không phí đầy đủ, với giá gồm pin có nguồn. Công thức khác không được suy diễn.
- parse.py: nhận kỳ hạn tháng; logic.py giữ cách mua và vai trò thu nhập/trả trước/mức góp/kỳ hạn. Hỏi xe, trả trước, mức góp và kỳ hạn lần lượt khi thiếu. Code guard tài chính bỏ qua FAQ/writer/API; không có con số production khi thiếu điều khoản.
- clarification.py: giữ term trong RAM, nhận câu ngắn theo trường cần hỏi và parse lại. Không lấy thu nhập làm ngân sách.
- tests/test_installment_policy.py: DataSource thật chỉ đọc; điều khoản SYNTHETIC TEST ONLY trong deepcopy RAM; SQLite/view dùng memory hoặc thư mục tạm.

### 3. Test đầu

Lệnh PowerShell (Python runtime hiện có):

```powershell
$env:PYTHONUTF8='1'
$env:TEMP=(Resolve-Path 'chat_cli_lab/tests').Path
$env:TMP=$env:TEMP
& 'C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m unittest discover -s chat_cli_lab/tests -p test_installment_policy.py -v
```

Kết quả đầu: 10/10 OK (0.329s). Kiểm thiếu từng trường, thiếu nguồn/hết hạn/phạm vi, ưu đãi khác hợp đồng, vai trò lương, input sai, lời bổ sung và FAQ privacy. Fixture giá 12 triệu, trả trước 5 triệu, 12 tháng không lãi/phí: gốc 7 triệu, 4 kỳ 583334 và 8 kỳ 583333 VNĐ. Đây là kiểm arithmetic tổng hợp, không phải chương trình vay thật.

### 4. Đối chiếu và tự phản biện

Các mục spec/task đã có: kiểm kê dữ liệu; hỏi cách mua khi chỉ có thu nhập; giữ tiền/kỳ hạn riêng; chỉ tính có nguồn; báo thiếu rõ; không suy duyệt vay/tỷ lệ lương; không lưu FAQ cá nhân.

Phát hiện/rủi ro và cách xử lý:

- Scope sai kiểu có thể gây lỗi hoặc so khớp chuỗi: kiểm dict/list trước membership.
- Hai hợp đồng cùng áp dụng không có cơ sở chọn: chặn và báo mơ hồ; thêm test.
- Lãi/phí/công thức ngoài nhánh hỗ trợ: báo thiếu/chưa hỗ trợ, không tự chọn công thức amortization; thêm test.
- Trả trước dưới tối thiểu hoặc bằng/vượt giá: yêu cầu sửa, không tính gốc âm; mức góp thấp chỉ báo vượt, không suy từ chối/duyệt vay.
- Chuyển trả thẳng khi đang pending trả góp: test mở rộng đạt 13/14, thất bại vì pending nhận là unrelated trước khi runtime đọc cách mua. Sửa resume nhận đổi trả thẳng như câu mới; runtime lưu cash. Test số âm và chuyển cách mua tách phiên bằng reset để không trộn câu số âm đang chờ.
- Bỏ nhánh trả góp legacy trùng đã không còn được đi tới; giữ một policy guard.

### 5. Test cuối và bàn giao

Chạy lại đúng lệnh trên sau thay đổi code cuối: **14/14 OK**, 0.432s. Test teardown tải lại Data v4 và kiểm fingerprint không đổi. Không chạy test chung, acceptance hay API live. Cập nhật AGENT, DATA_CONTRACT, spec/task và WORK_STATUS.

File sửa/tạo: installment.py, parse.py, logic.py, clarification.py, tests/test_installment_policy.py, DATA_CONTRACT.md, AGENT.md, spec/11_installment_policy.md, task/11_installment_policy.md, description/11_installment_policy.md và WORK_STATUS.md ở project root.

Giới hạn: Data v4 chưa có bộ hợp đồng đủ nguồn nên production không tính chính xác; công thức có lãi/phí khác chưa hỗ trợ. Kiểm riêng không chứng minh toàn suite; hồi quy chung để lượt sau. Không sửa Data v4/.env/FAQ thật; không branch/commit/push. Dừng trước phần 12.
