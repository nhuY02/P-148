# BACKLOG — QUẢN LÝ CÔNG VIỆC THEO SPRINT

> Mọi công việc của dự án, chia theo Sprint, liên kết với User Story, có hạn chót và người phụ trách rõ ràng.

---

# Sprint 1: Khởi động và Thiết kế (W1–W2)

| ID | Công việc | **Mô tả công việc** | US | Ưu tiên | Est | Phụ trách | Deadline | Trạng thái |
|---|---|---|---|---|---:|---|---|---|
| T-001 | Chốt Project Charter, phạm vi và KPI | Rà Brief/PRD; chốt in-scope, out-of-scope, mục tiêu SMART, tiêu chí phát hành và rủi ro. | US-001 → US-028 | P0 | 6h | Team Lead / Product | Cuối W1 | ✅ Hoàn thành |
| T-002 | Chốt kiến trúc và hợp đồng API | Thiết kế kiến trúc mục tiêu gồm Web, FastAPI, LangGraph, PostgreSQL, Vector DB và HITL. | US-001 → US-028 | P0 | 8h | Backend + AI/RAG | Cuối W1 | ✅ Hoàn thành |
| T-003 | Xây catalog Xe X có nguồn V1 | Chuẩn hóa mẫu xe, phiên bản, giá, pin, quãng đường, thời gian sạc, ngày cập nhật và nguồn dữ liệu. | US-002 → US-005 | P0 | 10h | AI/Data + Team Lead | Cuối W1 | 🚧 Đang làm |
| T-004 | Thiết kế bộ eval và guardrail | Soạn ≥50 câu thông số, 10–15 câu ngoài phạm vi và tiêu chí phát hiện số liệu không có nguồn. | US-013 → US-015, US-028 | P0 | 8h | AI/Data + QA | Đầu W2 | 🚧 Đang làm |
| T-005 | Thiết kế luồng + wireframe 2 vai trò + khảo sát người dùng | Thiết kế hành trình khách hàng, luồng xử lý của nhân viên và thu thập insight người dùng mục tiêu. | US-001, 008–012, 021, 027 | P1 | 8h | Frontend / UX | Cuối W2 | ✅ Hoàn thành |

---

# Sprint 2: Phát triển vòng 1 (29/09 – 07/10)

| ID | Công việc | **Mô tả công việc** | Ưu tiên | Est | Owner | Review | Deadline | Trạng thái |
|---|---|---|---|---:|---|---|---|---|
| T-006 | Setup backend | Tạo repo, khung FastAPI, PostgreSQL, Alembic Migration, Docker Compose, `.env`, cấu trúc routers/services/models, lint & format. | P0 | 6h | Hoàng Văn Tài | Nguyễn Minh Hiển | 30/09 | ✅ Hoàn thành |
| T-007 | Setup frontend + mock API | Khởi tạo React mobile-first, router, design tokens, layout khung, client theo OpenAPI và mock server để làm UI độc lập backend. | P0 | 8h | Nguyễn Minh Hiển | Hoàng Văn Tài | 01/10 | ⏳ Chưa làm |
| T-008 | Catalog mock + schema | Dựng catalog 10 mẫu xe (Evo, Feliz, Klara, Vento, Theon...), mỗi bản ghi có giá, pin, quãng đường, thời gian sạc, nguồn và ngày cập nhật; xuất JSON dùng chung. | P0 | 8h | Hà Trung Dũng | Trần Thị Như Ý | 01/10 | ✅ Hoàn thành |
| T-009 | Thiết kế state graph + API contract | Vẽ LangGraph (node, cạnh, điều kiện), định nghĩa State, chốt OpenAPI cho `/chat`, `orders`, `tools` và định dạng SSE. | P0 | 6h | Hà Trung Dũng | Tài + Hiển | 01/10 | ✅ Hoàn thành |
| T-010 | Xác thực, phân quyền và DB lõi | JWT Login, 2 role (Khách/Nhân viên), schema Users, Stores, Vehicles, Conversations, Messages và seed dữ liệu demo. | P0 | 12h | Hoàng Văn Tài | Nguyễn Minh Hiển | 05/10 | ✅ Hoàn thành |
| T-011 | Tool tính chi phí điện vs xăng | Xây hàm Python tính chi phí/km và chi phí/tháng theo km/ngày, giá điện, giá xăng; có unit test dưới 500 ms. | P0 | 6h | Trần Thị Như Ý | Hoàng Văn Tài | 05/10 | 🚧 Đang làm |
| T-012 | Graph tối thiểu | Router ý định, Slot Filling, Retrieve, Recommend mẫu + phiên bản và từ chối câu ngoài phạm vi; số liệu chỉ lấy từ RAG. | P0 | 12h | Hà Trung Dũng | Trần Thị Như Ý | 06/10 | ✅ Hoàn thành |
| T-013 | UI đăng nhập + chat streaming + thẻ đề xuất | Login, điều hướng theo role, Chat Streaming SSE, Quick Reply, thẻ đề xuất xe và trạng thái loading/lỗi/timeout. | P0 | 14h | Nguyễn Minh Hiển | Hà Trung Dũng | 06/10 | 🚧 Đang làm |
| T-014 | Tool trả góp + tìm cửa hàng | Tính trả góp (giá, trả trước, số tháng, lãi suất), tiền góp/tháng, tổng phải trả và tìm cửa hàng gần nhất bằng Haversine. | P0 | 8h | Trần Thị Như Ý | Hoàng Văn Tài | 06/10 | 🚧 Đang làm |
| T-015 | Embedding + Vector DB + Retrieval | Chunk catalog, tạo embedding, lưu Vector DB, Retrieve Top-K theo ngân sách/quãng đường và trả kèm nguồn, ngày cập nhật. | P0 | 10h | Trần Thị Như Ý | Hà Trung Dũng | 07/10 | ✅ Hoàn thành |

---

# Sprint 3: Phát triển vòng 2 & Sửa lỗi (08/10 – 13/10)

| ID | Công việc | **Mô tả công việc** | Ưu tiên | Est | Owner | Deadline | Trạng thái |
|---|---|---|---|---:|---|---|---|
| T-016 | Endpoint Chat SSE | POST `/chat` gọi graph, stream token về client, lưu state hội thoại vào DB và có timeout/fallback. | P0 | 8h | Hà Trung Dũng | 08/10 | ⏳ Chưa làm |
| T-017 | API Tool + Order API | Bọc Tool thành API, tạo API trả góp & đặt cọc, validate đầu vào và không lưu CCCD. | P0 | 12h | Hoàng Văn Tài | 09/10 | ⏳ Chưa làm |
| T-018 | API nhân viên duyệt đơn | Danh sách đơn chờ, duyệt/từ chối trả góp, xác nhận cọc, cập nhật trạng thái và ghi lịch sử thay đổi. | P0 | 8h | Hoàng Văn Tài | 12/10 | ⏳ Chưa làm |
| T-019 | Node gọi Tool + HITL trả góp | Gắn Tool chi phí, trả góp, cửa hàng vào Graph; dùng HITL để Agent chỉ tạo đơn và chờ nhân viên duyệt. | P0 | 12h | Hà Trung Dũng | 12/10 | ⏳ Chưa làm |
| T-020 | UI so sánh chi phí + Form đơn | Bảng so sánh điện/xăng, form trả góp, form đặt cọc và trang theo dõi trạng thái đơn. | P0 | 12h | Nguyễn Minh Hiển | 12/10 | ⏳ Chưa làm |
| T-021 | Bộ Eval + Baseline | 50 câu chuẩn + 10–15 câu ngoài phạm vi, Runner tự động, so sánh Baseline LLM với Agent và đo Accuracy/Hallucination. | P0 | 14h | Trần Thị Như Ý | 13/10 | ⏳ Chưa làm |
| T-022 | Rate limit + Token cap + Audit log | Giới hạn request, Token Budget, Audit Log, theo dõi độ trễ và chi phí LLM cho từng hội thoại. | P0 | 10h | Hoàng Văn Tài | 13/10 | ⏳ Chưa làm |

---

# Sprint 4: Hoàn thiện & Bàn giao (14/10 – 17/10)

| ID | Công việc | **Mô tả công việc** | Ưu tiên | Est | Owner | Deadline | Trạng thái |
|---|---|---|---|---:|---|---|---|
| T-023 | Luồng chốt cọc + đưa đến cửa hàng | Node đặt cọc, tạo đơn cọc mô phỏng, gợi ý cửa hàng gần nhất và chuyển nhân viên khi thiếu dữ liệu. | P1 | 10h | Hà Trung Dũng | 14/10 | ⏳ Chưa làm |
| T-024 | UI bản đồ + giao diện nhân viên | Leaflet/OpenStreetMap, danh sách cửa hàng, dashboard nhân viên, hồ sơ khách và thao tác duyệt đơn. | P1 | 14h | Nguyễn Minh Hiển | 14/10 | ⏳ Chưa làm |
| T-025 | Guardrails + Prompt theo Persona | Chống Prompt Injection, che PII, Persona (Sinh viên/Đi làm/Shipper), Few-shot Prompt và chạy Eval mỗi lần chỉnh Prompt. | P0 | 12h | Hà Trung Dũng | 15/10 | ⏳ Chưa làm |
| T-026 | Model Routing + Fallback | Model rẻ mặc định, chuyển model mạnh khi cần, timeout, fallback và so sánh chi phí bằng Eval. | P1 | 10h | Trần Thị Như Ý | 15/10 | ⏳ Chưa làm |
| T-027 | Thống kê + Backup + Log + Deploy Render | Dashboard thống kê, log lỗi/độ trễ/chi phí, backup DB và deploy Backend lên Render. | P0 | 12h | Hoàng Văn Tài | 15/10 | ⏳ Chưa làm |
| T-028 | UI nâng cao | So sánh nhiều mẫu, chế độ Shipper và dashboard chuyển đổi theo phân khúc. | P2 | 14h | Nguyễn Minh Hiển | 16/10 | ⏳ Chưa làm |
| T-029 | Deploy Vercel + Tối ưu Mobile | Deploy Frontend Vercel, kết nối Backend Render, tối ưu Lighthouse dưới 3 giây và kiểm thử trên điện thoại. | P0 | 8h | Nguyễn Minh Hiển | 17/10 | ⏳ Chưa làm |

---

# Ghi chú phụ thuộc quan trọng

## Backend
- **T-006 → T-010 → T-017 → T-018 → T-027**
- T-017 cần hoàn thành sau T-011 và T-014.

## AI / RAG
- **T-008 → T-015**
- **T-009 → T-012 → T-016 → T-019 → T-023 / T-025**

## Frontend
- **T-007 → T-013 → T-020 → T-024 → T-028 → T-029**

## Evaluation
- **T-004 → T-021 → T-025 → T-026**