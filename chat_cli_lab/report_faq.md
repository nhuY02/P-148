# Luồng FAQ – Jev – AI sau phần17

**Chính sách hiện hành mới nhất:** WriterClient dùng verified_cache schema3; lưu ngay đáp án public có nhiều chứng cứ/replay đúng scope dù chưa phản hồi. FAQ hit trước Vilao; đọc phản hồi và chọn nguồn cùng request khi miss. Reject ngừng dùng bản đó và cập nhật sau kiểm chứng. Phần liên quan được cache cùng cảnh báo, không biến thành đáp án trực tiếp. Thông tin phiên riêng không lưu công khai. Xem description/17_faq_reuse.md; mô tả sự kiện commit/RAM bên dưới là lịch sử schema2.

**Cập nhật mới:** runtime WriterClient dùng AI chọn chứng cứ trực tiếp qua plan_sources, thay gate từ khóa QueryFrame. FAQ hit vẫn kiểm nguồn/điều kiện; miss được AI đọc cả câu và ngữ cảnh, kể cả Jev unrelated. Nguồn và phép tính vẫn do code kiểm. Mô tả/flowchart bên dưới giữ lịch sử trước thay đổi; xem LOGIC_AND_JEV.md và description/17_ai_source_selection.md cho luồng mới.

**Trạng thái hiện hành:** mô tả runtime đã triển khai, gồm tool18, AI review, phản hồi tự nhiên và lưu FAQ theo sự kiện. Lịch sử đo giữ trong description; kết quả kiểm sau cleanup xem [log17](description/17_cleanup_and_docs.md).

## Flowchart

```mermaid
flowchart TD
    A[Người dùng] --> F[AI đọc phản hồi trong ngữ cảnh nếu có]
    F --> B[Code giữ dữ kiện và tìm FAQ ứng viên]
    B --> C[Jev: FAQDecision và mức liên quan]
    C --> D{Code kiểm FAQ hit hợp lệ?}
    D -- Có --> H[Trả FAQ đã kiểm]
    D -- Không --> E{Rõ ngoài chủ đề?}
    E -- Có --> O[Giới hạn phạm vi hỗ trợ]
    E -- Không --> P[AI lập QueryFrame hoặc ToolRequest]
    P --> V[Code kiểm entity, ref, số, vai trò và điều kiện]
    V --> S[Phiên hoặc làm rõ nếu cần]
    V --> G[EvidenceExecutor tra Data v4 hoặc registry gọi tool]
    G --> R[AI review chứng cứ; code kiểm ID và status]
    R --> W[Writer đề xuất answer_parts và canonical]
    W --> K[Code kiểm nội dung, giữ nguồn và giới hạn]
    K --> T[Trả đáp án; xuất JSON phiên]
    T --> Q{FAQ công khai đủ điều kiện?}
    Q -- Có --> N[Giữ ứng viên trong RAM]
    N --> X[Accept, chuyển câu hỏi hoặc đóng phiên]
    X --> Z[Kiểm lại nguồn rồi commit FAQ]
    Q -- Không --> L[Không lưu FAQ]
```

## Cách đọc

1. Jev xét FAQ và mức liên quan; code kiểm tương đương/cùng điều kiện/nguồn/TTL/disputed trước đọc FAQ.
2. Câu miss hoặc chưa chắc qua planner; typed QueryFrame/tool refs được kiểm trước chạy Data/ba tool. Không fallback nhãn intent cũ.
3. AI review chọn mức đáp ứng/ID chứng cứ; code lấy nội dung nguồn, giữ known entity khi bên khác thiếu. Tool trả inputs/provenance/assumptions/warnings; xe xăng tham chiếu không thành Honda.
4. Writer chỉ đề xuất parts đã cấp. Validator chặn thay số/điều kiện/nguồn/bỏ giới hạn. Có lỗi vẫn giữ chứng cứ đã kiểm; không bịa để đủ đáp án.
5. Static public answers đủ gate được giữ trong RAM. Chỉ commit sau accept rõ/chuyển câu/close và nguồn revalidation; không phản hồi không đồng nghĩa hài lòng. Reject đánh dấu disputed và yêu cầu AI phân tích lại.
6. Personal scenario, recommendation và related-only evidence không lưu FAQ. Session JSON là bản xuất kiểm tra, không phải nguồn fact hay DB runtime.

## Offline và kiểm lịch sử

Offline có executor riêng, không API hay writer admission FAQ. Các fixture intent/compose lịch sử chỉ ở tests/compatibility_fixtures.py, CLI dùng lớp hiện hành. Tests của fixture lịch sử được phân biệt với planner/executor/FAQ/tool mới và API live.

## Trả góp

Chính sách tài chính thật cần đầy đủ terms có nguồn/hiệu lực/scope, hiện Data v4 còn thiếu. QueryFrame trả góp vào gate policy trong EvidenceExecutor. Tool18 có thể tính mô phỏng từ giá/trả trước/kỳ hạn/lãi được cung cấp rõ; không phải ưu đãi/hợp đồng/xét duyệt, chưa gồm phí/bảo hiểm. Giá điện/xăng hiện không có default đã xác minh trong adapter.

[Xem contract](DATA_CONTRACT.md) · [Cách chạy và trace](README.md) · [Logic](LOGIC_AND_JEV.md) · [Kế hoạch lịch sử](PLAN_FAQ_GATE_AI.md).
