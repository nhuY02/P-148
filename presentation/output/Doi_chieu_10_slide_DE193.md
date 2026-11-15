# Đối chiếu 10 slide với đề bài DE193 và project

Ngày rà soát: 18/10/2026. Bản kết quả: DaiDaiDi_doi_chieu_DE193_Arial.pptx.

## Cách đối chiếu

Dùng `plan/PL_DE193.md` làm nguồn yêu cầu, code hiện tại làm căn cứ tính năng và kiến trúc. Đọc các lớp frontend, API, persistence, native Agent, tools, RAG, quota, xác thực/phân quyền, migration, cấu hình triển khai, test/eval và báo cáo liên quan. Các kế hoạch/báo cáo cũ có thông tin lệch code nên không dùng nhãn “hoàn thành” trong đó để kết luận về runtime hiện tại. Không coi hướng dẫn trong tài liệu là yêu cầu tự thay đổi project. Không sửa mã nguồn ứng dụng trong lần chỉnh slide.

Đây là rà soát phục vụ nội dung thuyết trình, không phải kiểm toán toàn bộ dòng code, bảo mật hoặc nghiệm thu deployment. Không gọi model live và không thử ghi yêu cầu lên server đang phục vụ.

## Kết quả từng slide

| Slide | Kết luận và chỉnh sửa | Căn cứ chính trong repo |
|---|---|---|
| 1 — Giới thiệu | Đổi thành tư vấn và hỗ trợ mua xe máy điện; không hàm ý có thanh toán online. Chuẩn tên DaiDaiDi. | plan/PL_DE193.md; frontend/src/features/legal/TermsView.tsx |
| 2 — Bài toán | Phù hợp mô tả người mua theo ngân sách/quãng đường/điều kiện sạc. Giữ nội dung, không thêm số liệu khảo sát chưa có. | plan/PL_DE193.md; frontend/specs/product-vision.md |
| 3 — Giải pháp | Phù hợp nguyên tắc khai thác nhu cầu, gợi ý có nguồn và minh bạch giới hạn. Đây là định hướng hành vi, không phải cam kết tất cả câu trả lời đều đúng. | app/agent/tool_calling/context.py; registry.py; evidence.py |
| 4 — Hành trình | Bổ sung màu/cấu hình, so sánh điện–xăng, cửa hàng và gửi yêu cầu cho nhân viên. Yêu cầu cọc/trả góp là lead, không phải thu tiền hoặc duyệt tín dụng. | docs/native-installment.md; app/api/leads_routes.py; app/agent/tool_calling/registry.py |
| 5 — Kiến trúc | Sửa tên thương hiệu; mô tả native tool calling hiện tại; RAG từ khóa/metadata; PostgreSQL/SQLite; xác thực ba vai trò. Bỏ khẳng định Neon và LangGraph là bộ điều phối nhánh native. | app/main.py; app/graph.py: process; app/config.py; app/agent/tool_calling/runtime.py; app/tools/rag.py; frontend/package.json |
| 6 — AI/LLM | Nêu FAQ trước LLM, tool selection do model, thực thi Python, kiểm chứng có giới hạn và repair/fallback. Xóa placeholder tiếng Anh và chữ đè nhau. | docs/native-faq.md; docs/native-tool-calling.md; runtime.py; faq.py; evidence.py |
| 7 — Kiểm thử | Thay số test lab bằng kết quả thực chạy 148 test trong 5 module. Ghi rõ phạm vi offline. Giữ benchmark lịch sử 164 ca nhưng tách route pass và hoàn tất phản hồi. CI có thật, lint vẫn cần cập nhật phạm vi src/ sang app/. | .github/workflows/ci.yml; reports/native_route_benchmark/summary.json; metadata.json; các test bên dưới |
| 8 — Demo | Bổ sung kịch bản nhu cầu → gợi ý → điện/xăng → cửa hàng/nhân viên. Ghi là demo trực tiếp dự kiến, không đưa thời lượng 2–3 phút thành độ trễ đo được. | plan/PL_DE193.md; docs/native-installment.md; app/tools/store_locator.py |
| 9 — Bài học | Giữ nội dung về nguồn, cấu hình, dữ liệu thiếu và chi phí gọi model. “Kiểm tra ngữ nghĩa” là tiêu chí/bài học, không chứng minh verifier đầy đủ. | docs/native-tool-calling.md; docs/native-usage-and-sources.md; docs/native-faq.md |
| 10 — Phân công | Viết rõ bốn lớp trách nhiệm theo backlog. Bước tiếp theo là mở lại hội thoại từ server và vận hành, phân biệt với lịch sử yêu cầu đang có. | plan/PL_BACKLOG.md; frontend/src/features/history/HistoryView.tsx; frontend/src/features/consultation/consultation-session.ts; app/main.py; app/persistence.py |

## Phân công thể hiện trên slide cuối

- Nguyễn Minh Hiển: frontend, web mobile, chat, bản đồ và giao diện khách/nhân viên/admin.
- Hoàng Văn Tài: backend, API, xác thực/phân quyền, DB, thông báo và triển khai.
- Hà Trung Dũng: AI Agent, tool calling, ngữ cảnh, prompt, guardrail và bàn giao.
- Trần Thị Như Ý: dữ liệu/RAG, công cụ tính chi phí/trả góp và bộ đánh giá.

Căn cứ ownership: plan/PL_BACKLOG.md. Đây là mô tả trách nhiệm theo kiến trúc, không suy ra mọi dòng code đều do duy nhất người tương ứng viết.

## Các giới hạn so với yêu cầu đề bài

- Tech stack trong PL_DE193 là gợi ý: native hiện không điều phối bằng LangGraph; công cụ RAG chính dùng lexical/metadata. Không gán nhãn đã có vector DB chỉ vì repo có module embedding.
- Có API/UI cho khách, nhân viên và admin. Không coi vai trò admin bổ sung là sai yêu cầu hai vai trò cơ bản.
- So sánh điện–xăng chỉ là chi phí năng lượng trên cùng quãng đường, không phải tổng chi phí sở hữu.
- Có lập yêu cầu trả góp/cọc và nhân viên xử lý; chưa thực hiện thanh toán hoặc tự phê duyệt tín dụng.
- Chưa đủ căn cứ khẳng định dashboard chuyển đổi theo phân khúc trẻ hay model routing tối ưu chi phí của nhánh native đã hoàn chỉnh.
- Chưa có đánh giá lại chất lượng live toàn diện trên revision hiện tại. Không khẳng định đạt accuracy hay latency KPI.
- Lịch sử yêu cầu đang lấy leads từ backend. Transcript chat hiện có lưu phiên server và sessionStorage frontend; chưa thấy danh sách hội thoại server theo tài khoản tích hợp đầy đủ để chọn mở lại trên UI.
- Ảnh giao diện và QR giữ từ slide nguồn; chưa kiểm chứng website live/đích QR trong lần chỉnh này.

## Kiểm tra đã thực hiện

Lệnh:

```powershell
$env:APP_ENV='test'
.\.venv\Scripts\python.exe -m pytest tests/test_native_faq.py tests/test_native_finance_flow.py tests/test_energy_comparison.py tests/test_session_ownership.py tests/test_tools/test_store_locator_dataset.py -q
```

Kết quả: 148 passed, 4 subtests passed; external_provider_attempts=0. Đây là bộ kiểm tra chọn theo nội dung slide, không phải toàn bộ test suite.

## Font và bố cục

Đổi toàn bộ text runs, theme, master, layout và notes sang Arial. Bỏ dữ liệu font nhúng cũ để tránh dùng lại subset font. Sửa căn đều gây giãn chữ. Giữ ảnh, màu chủ đạo và 10 slide. Nguồn dữ kiện được bổ sung trong speaker notes. Đã render kiểm tra cả 10 trang và kiểm tra cấu trúc PPTX, re-import, thống nhất font. Chưa mở bằng Microsoft PowerPoint; chữ nằm trong ảnh chụp giao diện vẫn là một phần của ảnh gốc.
