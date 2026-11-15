# Đề tài VF020-17 — AI Agent Tư vấn & bán xe máy điện Xe X cho khách phổ thông

| Mục | Nội dung |
|------|----------|
| **STT** | 193 |
| **Khối** | Xe X kinh doanh O2O (Xe X O2O) (VSF) |
| **Mã đề** | VF020-17 |
| **Tên đề tài** | AI Agent Tư vấn & bán xe máy điện Xe X cho khách phổ thông |
| **Max team / đề tài** | 2 |

---

## Mô tả bài toán
### Thực trạng
Phân khúc xe máy điện Xe X (Evo, Feliz, Klara, Vento, Theon...) nhắm khách phổ thông, học sinh–sinh viên, shipper với hành vi mua nhanh, nhạy giá, quan tâm quãng đường/sạc/độ bền; nhu cầu tư vấn khác hẳn ô tô và showroom khó phục vụ số đông này hiệu quả.

### Vấn đề
Cần AI Agent tư vấn chọn xe máy điện theo nhu cầu (đi học/đi làm/chở hàng), ngân sách và quãng đường/ngày; giải thích pin/quãng đường thực tế, chi phí so với xe xăng; đề xuất màu + phiên bản, gợi ý trả góp nhẹ, và chốt đặt cọc/đến cửa hàng gần nhất.

### Ràng buộc
Thông số quãng đường/giá phải chính xác & tránh phóng đại (đạo đức quảng cáo); HITL cho nhân viên với đơn trả góp; bảo mật thông tin khách (nhiều khách trẻ); cảnh báo ước tính; kiểm soát chi phí cho lưu lượng lớn.

---

## Tech stack gợi ý

- LangGraph điều phối hội thoại nhanh gọn
- LLM (ưu tiên model chi phí thấp) + routing để tiết kiệm
- RAG catalogue xe mới điện + chính sách/pin trên vector DB
- Tool tính chi phí sử dụng & trả góp
- Backend FastAPI + PostgreSQL
- Frontend React responsive tối ưu mobile + bản đồ cửa hàng
- Deploy Vercel + Render

---

## Yêu cầu đầu ra

### Cơ bản

- Web/App mobile-first deploy, 2 vai trò (khách/nhân viên cửa hàng)
- Agent tư vấn nhanh chọn xe máy điện theo nhu cầu + ngân sách
- So sánh chi phí đi xe xăng
- Đề xuất màu + đặt cọc/tìm cửa hàng
- HITL cho trả góp
- Xử lý câu hỏi ngoài phạm vi

### Nâng cao

- Cá nhân hóa cho nhóm shipper (chở hàng, quãng đường lớn)
- So sánh nhiều mẫu
- Model routing tối ưu chi phí + độ trôi phí/hội thoại
- Eval độ chính xác thông số >50 câu
- Dashboard chuyển đổi theo phân khúc trẻ