# Báo cáo giải thích luồng FAQ – Jev – AI của `chat_cli_lab`

**Ngày ghi nhận:** 2026-10-10  
**Trạng thái:** tài liệu giải thích **luồng dự kiến**, chưa phải mô tả runtime đã triển khai đầy đủ. Kế hoạch triển khai từng task nằm trong [PLAN_FAQ_GATE_AI.md](PLAN_FAQ_GATE_AI.md).

## 1. Flowchart

Sơ đồ dưới đây được trích từ kế hoạch tại thời điểm lập báo cáo:

```mermaid
flowchart TD
    A[Người dùng] --> B[Code giữ dữ kiện gốc và tìm FAQ ứng viên]
    B --> C[Jev xét FAQ tương đương và mức liên quan]
    C --> D{FAQ hit được code kiểm hợp lệ?}
    D -- Có --> H[Trả FAQ đã kiểm]
    D -- Không --> E{Mức liên quan}
    E -- Rõ ràng ngoài chủ đề --> O[Trả lời ngắn về phạm vi hỗ trợ]
    E -- Liên quan hoặc chưa chắc --> F[AI hiểu câu thành QueryFrame]
    F --> Q{AI xác định được ý?}
    Q -- Ngoài chủ đề --> O
    Q -- Chưa --> P[Hỏi làm rõ và giữ câu đang chờ trong phiên]
    Q -- Rồi --> G[Code kiểm và tra Data v4]
    G --> I{Có chứng cứ đúng điều kiện?}
    I -- Không --> J[Nói rõ thiếu dữ liệu hoặc hỏi thêm]
    I -- Có --> K[AI viết đáp án từ chứng cứ]
    K --> L[Code kiểm đáp án và gắn nguồn]
    L --> M{Đáp án FAQ dùng chung được?}
    M -- Có --> N[Lưu FAQ an toàn rồi trả lời]
    M -- Không --> R[Chỉ trả lời; không lưu FAQ]
```

Có thể đọc sơ đồ qua ba câu hỏi nối tiếp:

1. FAQ đã có đáp án **đúng cho chính điều kiện đang hỏi** chưa?
2. Nếu chưa, câu hỏi có thuộc phạm vi tư vấn xe không?
3. Nếu có, Data v4 có chứng cứ đúng điều kiện để trả lời không?

## 2. Giải thích từng đoạn

### A → B: nhận câu và tìm FAQ ứng viên

Code giữ câu người dùng và các chi tiết có thể kiểm lại như tên xe, số tiền, dấu âm, đơn vị, cấu hình pin hoặc địa phương. Nó tìm vài FAQ gần nghĩa để Jev xem. **Ứng viên chỉ là đề cử**, chưa được lấy đáp án ra trả. Câu hỏi không có ứng viên vẫn tiếp tục tới Jev để xét mức liên quan.

### B → C: Jev đưa ra hai nhận định

Jev chọn một FAQ tương đương hoặc `none`, đồng thời đánh giá câu hỏi `related` (liên quan), `unrelated` (ngoài chủ đề) hay `uncertain` (chưa chắc). Jev không tra Data v4, không xác nhận đủ chứng cứ và không viết đáp án. Một FAQ miss không có nghĩa câu hỏi ngoài chủ đề.

### C → D → H: code kiểm FAQ trước khi dùng lại

Jev có thể thấy hai câu gần nghĩa nhưng bỏ qua khác biệt làm đổi đáp án. Ví dụ FAQ hỏi **giá Evo gồm pin**, còn người dùng hỏi **giá Evo chưa gồm pin**: không được trả đáp án FAQ cũ. Code phải kiểm cùng xe, cùng điều kiện, phủ định, cấu hình pin, địa phương, số, toán tử và đơn vị; đồng thời kiểm hạn dùng, nguồn, trạng thái và fingerprint Data v4. Quyết định Jev mâu thuẫn hoặc điều kiện còn mơ hồ cũng chặn FAQ hit. Chỉ khi kiểm đạt mới trả đáp án đã lưu và kết thúc lượt.

### D → E → O/F: phân biệt ngoài chủ đề với câu mới

Nếu không dùng được FAQ, câu **rõ ràng ngoài chủ đề** nhận lời đáp ngắn về phạm vi hỗ trợ. Câu liên quan hoặc Jev chưa chắc được chuyển cho AI hiểu tiếp để tránh từ chối nhầm. Ví dụ “Thời tiết hôm nay?” có thể ở nhánh ngoài chủ đề; “Tôi lương 8 triệu/tháng” trong cuộc trò chuyện mua xe vẫn có liên quan dù không trùng FAQ. Nếu AI xác định một câu Jev chưa chắc thực ra ngoài chủ đề, nó cũng đi về nhánh O.

### F → Q → P/G: AI hiểu ý, code kiểm yêu cầu

AI tạo `QueryFrame`: một phiếu yêu cầu có kiểu, **chưa phải câu trả lời**. Nó mô tả thao tác như tra thông số, so sánh, liệt kê hoặc gợi ý xe, cùng xe và điều kiện cần dùng. Prompt giúp AI phân biệt “ngân sách 8 triệu” (`purchase_budget`) với “lương 8 triệu/tháng” (`monthly_income`), tiền trả trước và mức góp tối đa mỗi tháng. Code kiểm lại số, dấu, đơn vị, vai trò của số tiền và xe trước khi sử dụng; AI không được tự đặt fact hay nguồn.

Nếu chưa rõ ý, hệ thống hỏi một câu ngắn và giữ câu đang chờ trong **phiên chat**. Ví dụ `-20 km/h` đứng một mình chưa đủ để hiểu là dấu đầu dòng, số âm hay “dưới 20 km/h”; hệ thống hỏi lại. Khi người dùng bổ sung, hai lượt được ghép ngữ cảnh rồi mới tra dữ liệu. Câu chờ làm rõ chưa phải FAQ có đáp án.

### G → I → J/K: code tra Data v4 và xét chứng cứ

Code đọc Data v4 theo QueryFrame để lấy fact và nguồn **đúng điều kiện**. Với ngân sách 15 triệu, nó lọc giá xe theo 15 triệu; ngân sách 20 triệu thì chạy lại cùng thao tác với tham số mới. Nếu thiếu fact đúng câu hỏi, hệ thống nói rõ thiếu dữ liệu hoặc hỏi thêm; AI không được tự suy giá, thông số hay chính sách trả góp. Có chứng cứ phù hợp thì chuyển các fact có nguồn cho AI viết lời đáp.

### K → L → M → N/R: viết, kiểm rồi quyết định có lưu FAQ

AI diễn đạt từ chứng cứ đã chọn. Code kiểm lại tên xe, số, điều kiện, phủ định và nguồn rồi tự gắn trích dẫn. Nếu lời viết không qua kiểm, dùng câu an toàn thay vì hiển thị khẳng định không có chứng cứ. Sau đó code xét **khả năng dùng lại**: Q&A công khai, đã kiểm và không phụ thuộc hồ sơ cá nhân có thể lưu vào FAQ. Gợi ý xe theo ngân sách, thu nhập, quãng đường hoặc phép tính trả góp chỉ trả cho lượt đó, **không tạo một FAQ cho từng con số**.

## 3. Ví dụ đi hết các nhánh

| Câu người dùng | Đường đi dự kiến | Kết quả cần có |
| --- | --- | --- |
| “Evo có cổng USB không?” và đã có FAQ còn hợp lệ | B → C → D → H | Trả đáp án FAQ đã kiểm, kèm nguồn; không cần AI viết lại. |
| “Evo giá chưa gồm pin?” nhưng ứng viên FAQ nói giá gồm pin | B → C → D (trượt) → E → F → G | Không dùng đáp án sai điều kiện; tra Data v4 cho loại giá được hỏi. |
| “Ngân sách 15 triệu, gợi ý xe” | FAQ miss → AI tạo QueryFrame → code lọc Data v4 → AI viết → không lưu FAQ | Chỉ liệt kê xe có giá mua gồm pin không vượt ngân sách và có chứng cứ; lần sau đổi ngân sách thì tính lại. |
| “Lương tôi 8 triệu/tháng” | FAQ miss → AI hiểu là thu nhập → hỏi cách mua/thông tin còn thiếu | Không coi 8 triệu là ngân sách mua xe; không khẳng định đủ điều kiện vay. |
| “-20 km/h” | FAQ miss → AI thấy mơ hồ → P | Hỏi người dùng muốn nói gì; giữ câu trong phiên, chưa tạo FAQ. |
| “Thời tiết hôm nay?” | Jev xác định rõ ngoài chủ đề → O | Nói ngắn rằng chatbot hỗ trợ tư vấn xe. |
| Câu hỏi về xe nhưng Data v4 không có fact đúng điều kiện | FAQ miss → F → G → I → J | Nêu rõ chưa đủ dữ liệu; không tạo fact từ trí nhớ AI. |

Các câu trả lời và đường đi trong bảng là **hành vi mục tiêu để kiểm thử**, không phải log thực tế. Ví dụ “ngân sách 15 triệu” không khẳng định Data v4 hiện có mẫu xe cụ thể nào trong mức đó.

## 4. Dữ liệu được lưu ở đâu

| Nơi | Lưu gì | Không lưu gì |
| --- | --- | --- |
| FAQ SQLite; bản xem `state/faq_view.md` | Câu chuẩn công khai, đáp án dùng lại được đã kiểm, điều kiện, nguồn và hạn dùng. | Hồ sơ cá nhân, câu chưa rõ ý, đáp án gợi ý theo từng số tiền. |
| Phiên chat | Hồ sơ đã xác nhận, vai trò của số tiền, câu chờ làm rõ và ngữ cảnh lượt trước. | Không tự đẩy nội dung phiên thành FAQ chung. |
| Data v4 | Catalog, fact, chính sách và nguồn để tra/tính. | Không được sửa chỉ để làm cho một đáp án có vẻ đúng. |

**FAQ** là *Frequently Asked Questions* — **câu hỏi thường gặp**. **FAQ hit** là câu hỏi hiện tại khớp một FAQ và vượt qua kiểm tra điều kiện để dùng lại đáp án. **FAQ miss** là chưa thể dùng FAQ; vẫn có thể trả lời bằng Data v4. **QueryFrame** là yêu cầu có cấu trúc do AI đề xuất và code kiểm. **Fingerprint** là dấu nhận diện phiên bản dữ liệu nguồn để biết đáp án FAQ có còn khớp dữ liệu hiện tại hay không.

## 5. Ranh giới với code hiện tại

Tài liệu này giải thích **thiết kế đã chốt để triển khai từng task**. Runtime hiện vẫn cho Jev chọn intent; `FAQStore.candidates()` còn phụ thuộc intent; `_recommend()` có thể gợi ý xe khi chưa có ngân sách. Việc Jev xét mức liên quan, AI tạo QueryFrame mới, chính sách chỉ gợi ý sau khi có ngân sách và quy tắc lưu FAQ theo tham số **chưa được triển khai đầy đủ**. Xem [kế hoạch mười task](PLAN_FAQ_GATE_AI.md) để thực hiện và kiểm chứng theo thứ tự.
