# 300 ca kiểm thử thủ công FAQ

**Mục đích:** bạn tự nhập từng câu vào CLI và so kết quả với đáp án kỳ vọng. Tác giả không chạy CLI hay test hộ.

**Cách ghi:** sau mỗi câu, ghi câu trả lời thực tế vào cột “Kết quả thực tế” trong JSON hoặc bảng theo dõi riêng; đánh `PASS` nếu route/ý chính đúng, `FAIL` nếu sai. Không đòi đúng nguyên văn.

**Diễn giải nhóm:** `exact_normalization` kiểm tra hoa/thường, dấu, dấu câu và khoảng trắng; `paraphrase_acceptance_target` là mục tiêu bắt đúng ngữ nghĩa và có thể chưa được nối vào leader flow hiện tại; `same_topic_boundary` phải tránh nhầm câu hỏi cụ thể thành FAQ chung; `compound_faq_plus_vehicle` phải tách hai ý; `out_of_faq_scope` không được trả nhầm bằng FAQ.

## Đáp án kỳ vọng

- **A1:** FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **A2:** FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **A3:** FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **A4:** FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **E1:** Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **E2:** Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **E3:** Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **E4:** Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.

## Danh sách câu hỏi

### FAQ-001 — exact_normalization

- **Câu hỏi:** Cần lưu ý gì để sạc xe an toàn tại nhà?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-002 — exact_normalization

- **Câu hỏi:** CẦN LƯU Ý GÌ ĐỂ SẠC XE AN TOÀN TẠI NHÀ?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-003 — exact_normalization

- **Câu hỏi:** Can luu y gi de sac xe an toan tai nha?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-004 — exact_normalization

- **Câu hỏi:** CAN LUU Y GI DE SAC XE AN TOAN TAI NHA?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-005 — exact_normalization

- **Câu hỏi:** Cần lưu ý gì để sạc xe an toàn tại nhà
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-006 — exact_normalization

- **Câu hỏi:** Cần lưu ý gì để sạc xe an toàn tại nhà.
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-007 — exact_normalization

- **Câu hỏi:** Cần lưu ý gì để sạc xe an toàn tại nhà!
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-008 — exact_normalization

- **Câu hỏi:** Cần lưu ý gì để sạc xe an toàn tại nhà...
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-009 — exact_normalization

- **Câu hỏi:**   Cần lưu ý gì để sạc xe an toàn tại nhà?  
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-010 — exact_normalization

- **Câu hỏi:** Cần  lưu  ý  gì  để  sạc  xe  an  toàn  tại  nhà?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-011 — exact_normalization

- **Câu hỏi:** Xe điện có an toàn khi sạc trong nhà không?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-012 — exact_normalization

- **Câu hỏi:** XE ĐIỆN CÓ AN TOÀN KHI SẠC TRONG NHÀ KHÔNG?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-013 — exact_normalization

- **Câu hỏi:** Xe dien co an toan khi sac trong nha khong?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-014 — exact_normalization

- **Câu hỏi:** XE DIEN CO AN TOAN KHI SAC TRONG NHA KHONG?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-015 — exact_normalization

- **Câu hỏi:** Xe điện có an toàn khi sạc trong nhà không
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-016 — exact_normalization

- **Câu hỏi:** Xe điện có an toàn khi sạc trong nhà không.
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-017 — exact_normalization

- **Câu hỏi:** Xe điện có an toàn khi sạc trong nhà không!
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-018 — exact_normalization

- **Câu hỏi:** Xe điện có an toàn khi sạc trong nhà không...
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-019 — exact_normalization

- **Câu hỏi:**   Xe điện có an toàn khi sạc trong nhà không?  
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-020 — exact_normalization

- **Câu hỏi:** Xe  điện  có  an  toàn  khi  sạc  trong  nhà  không?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-021 — exact_normalization

- **Câu hỏi:** Các hạng mục bảo dưỡng định kỳ gồm những gì?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-022 — exact_normalization

- **Câu hỏi:** CÁC HẠNG MỤC BẢO DƯỠNG ĐỊNH KỲ GỒM NHỮNG GÌ?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-023 — exact_normalization

- **Câu hỏi:** Cac hang muc bao duong dinh ky gom nhung gi?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-024 — exact_normalization

- **Câu hỏi:** CAC HANG MUC BAO DUONG DINH KY GOM NHUNG GI?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-025 — exact_normalization

- **Câu hỏi:** Các hạng mục bảo dưỡng định kỳ gồm những gì
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-026 — exact_normalization

- **Câu hỏi:** Các hạng mục bảo dưỡng định kỳ gồm những gì.
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-027 — exact_normalization

- **Câu hỏi:** Các hạng mục bảo dưỡng định kỳ gồm những gì!
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-028 — exact_normalization

- **Câu hỏi:** Các hạng mục bảo dưỡng định kỳ gồm những gì...
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-029 — exact_normalization

- **Câu hỏi:**   Các hạng mục bảo dưỡng định kỳ gồm những gì?  
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-030 — exact_normalization

- **Câu hỏi:** Các  hạng  mục  bảo  dưỡng  định  kỳ  gồm  những  gì?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-031 — exact_normalization

- **Câu hỏi:** Xe điện cần bảo dưỡng những gì?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-032 — exact_normalization

- **Câu hỏi:** XE ĐIỆN CẦN BẢO DƯỠNG NHỮNG GÌ?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-033 — exact_normalization

- **Câu hỏi:** Xe dien can bao duong nhung gi?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-034 — exact_normalization

- **Câu hỏi:** XE DIEN CAN BAO DUONG NHUNG GI?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-035 — exact_normalization

- **Câu hỏi:** Xe điện cần bảo dưỡng những gì
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-036 — exact_normalization

- **Câu hỏi:** Xe điện cần bảo dưỡng những gì.
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-037 — exact_normalization

- **Câu hỏi:** Xe điện cần bảo dưỡng những gì!
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-038 — exact_normalization

- **Câu hỏi:** Xe điện cần bảo dưỡng những gì...
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-039 — exact_normalization

- **Câu hỏi:**   Xe điện cần bảo dưỡng những gì?  
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-040 — exact_normalization

- **Câu hỏi:** Xe  điện  cần  bảo  dưỡng  những  gì?
- **Route kỳ vọng:** `faq_exact`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Biến thể chuẩn hóa; kỳ vọng cùng FAQ với câu gốc.
- **Kết quả bạn tự ghi:** `________`

### FAQ-041 — paraphrase_acceptance_target

- **Câu hỏi:** Ở nhà sạc xe điện thế nào cho an toàn?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-042 — paraphrase_acceptance_target

- **Câu hỏi:** Muốn sạc xe tại nhà an toàn thì cần chú ý gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-043 — paraphrase_acceptance_target

- **Câu hỏi:** Trước khi cắm sạc xe ở nhà tôi cần lưu ý điều gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-044 — paraphrase_acceptance_target

- **Câu hỏi:** Có nguyên tắc nào để sạc xe an toàn ở nhà không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-045 — paraphrase_acceptance_target

- **Câu hỏi:** Làm sao để đảm bảo an toàn lúc sạc xe tại nhà?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-046 — paraphrase_acceptance_target

- **Câu hỏi:** Sạc xe trong nhà cần tránh những điều gì để an toàn?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-047 — paraphrase_acceptance_target

- **Câu hỏi:** Cho mình xin lưu ý khi sạc xe điện ở nhà với.
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-048 — paraphrase_acceptance_target

- **Câu hỏi:** Khi sạc xe tại nhà có điều gì không nên làm?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-049 — paraphrase_acceptance_target

- **Câu hỏi:** Những điều cần nhớ để sạc xe ở nhà an toàn là gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-050 — paraphrase_acceptance_target

- **Câu hỏi:** Tôi cần chuẩn bị và chú ý gì khi sạc xe ở nhà?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-051 — paraphrase_acceptance_target

- **Câu hỏi:** Sạc điện cho xe tại nhà sao cho đúng cách và an toàn?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-052 — paraphrase_acceptance_target

- **Câu hỏi:** Có lưu ý an toàn nào lúc sạc xe sau khi vừa chạy đường dài không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-053 — paraphrase_acceptance_target

- **Câu hỏi:** Pin xe còn nóng thì sạc ở nhà có cần chờ không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-054 — paraphrase_acceptance_target

- **Câu hỏi:** Sạc xe sau khi chạy tải nặng nên làm thế nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-055 — paraphrase_acceptance_target

- **Câu hỏi:** Có nên cất bộ sạc đang cắm điện trong cốp xe không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-056 — paraphrase_acceptance_target

- **Câu hỏi:** Để cục sạc hoạt động trong cốp có an toàn không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-057 — paraphrase_acceptance_target

- **Câu hỏi:** Pin nóng sau khi đi xe thì cần xử lý ra sao trước lúc sạc?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-058 — paraphrase_acceptance_target

- **Câu hỏi:** Sạc qua đêm ở nhà có phải lúc nào cũng an toàn không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-059 — paraphrase_acceptance_target

- **Câu hỏi:** Tôi muốn biết các lưu ý chung khi sạc xe điện tại nhà.
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-060 — paraphrase_acceptance_target

- **Câu hỏi:** Nhắc tôi những quy tắc an toàn cơ bản khi sạc xe ở nhà.
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A1` — FAQ sạc an toàn tại nhà: Nếu pin vừa hoạt động nặng hoặc còn nóng, hãy để pin nguội trước khi sạc. Không bọc/nhốt bộ sạc đang hoạt động trong cốp. Không khẳng định sạc qua đêm luôn an toàn; cần theo điều kiện và hướng dẫn đúng mẫu xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-061 — paraphrase_acceptance_target

- **Câu hỏi:** Sạc xe điện ở trong nhà có ổn không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-062 — paraphrase_acceptance_target

- **Câu hỏi:** Có thể cắm sạc xe điện trong nhà được chứ?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-063 — paraphrase_acceptance_target

- **Câu hỏi:** Tôi sạc xe trong nhà thì cần bảo đảm điều kiện nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-064 — paraphrase_acceptance_target

- **Câu hỏi:** Không gian sạc xe điện trong nhà nên như thế nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-065 — paraphrase_acceptance_target

- **Câu hỏi:** Sạc xe trong phòng cần tránh các yếu tố gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-066 — paraphrase_acceptance_target

- **Câu hỏi:** Đặt xe sạc trong nhà có cần chỗ thông thoáng không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-067 — paraphrase_acceptance_target

- **Câu hỏi:** Khu vực sạc xe ở nhà cần khô ráo hay không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-068 — paraphrase_acceptance_target

- **Câu hỏi:** Có nguy hiểm gì khi sạc xe điện ở trong nhà không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-069 — paraphrase_acceptance_target

- **Câu hỏi:** Sạc xe trong nhà cần tránh nước và nguồn nhiệt thế nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-070 — paraphrase_acceptance_target

- **Câu hỏi:** Cho hỏi điều kiện an toàn cho chỗ sạc xe điện trong nhà.
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-071 — paraphrase_acceptance_target

- **Câu hỏi:** Nhà tôi có thể sạc xe điện bên trong không, cần lưu ý gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-072 — paraphrase_acceptance_target

- **Câu hỏi:** Chỗ sạc trong nhà cần tránh để gần vật gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-073 — paraphrase_acceptance_target

- **Câu hỏi:** Nên để xe ở đâu trong nhà khi cắm sạc?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-074 — paraphrase_acceptance_target

- **Câu hỏi:** Sạc xe điện trong nhà có cần dùng đúng bộ sạc không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-075 — paraphrase_acceptance_target

- **Câu hỏi:** Nguồn điện dùng sạc xe trong nhà cần phù hợp ra sao?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-076 — paraphrase_acceptance_target

- **Câu hỏi:** Khi sạc trong nhà nên tránh nắng nóng và độ ẩm thế nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-077 — paraphrase_acceptance_target

- **Câu hỏi:** Làm thế nào để bố trí chỗ sạc xe điện an toàn trong nhà?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-078 — paraphrase_acceptance_target

- **Câu hỏi:** Có cần thông gió cho khu vực sạc xe trong nhà không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-079 — paraphrase_acceptance_target

- **Câu hỏi:** Điều kiện chung nào giúp sạc xe điện trong nhà an toàn?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-080 — paraphrase_acceptance_target

- **Câu hỏi:** Tôi muốn hỏi nguyên tắc an toàn khi sạc xe ở không gian trong nhà.
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A2` — FAQ sạc trong nhà: Chọn nơi khô ráo, thông thoáng; tránh nắng trực tiếp, nhiệt, nước/ẩm và vật dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Mốc nhiệt độ có thể khác theo mẫu xe, nên không áp một ngưỡng chung cho mọi xe.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-081 — paraphrase_acceptance_target

- **Câu hỏi:** Đến kỳ bảo dưỡng thì cần kiểm tra những bộ phận nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-082 — paraphrase_acceptance_target

- **Câu hỏi:** Xe điện định kỳ nên xem lại các hạng mục gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-083 — paraphrase_acceptance_target

- **Câu hỏi:** Checklist kiểm tra xe ở mỗi lần bảo dưỡng gồm gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-084 — paraphrase_acceptance_target

- **Câu hỏi:** Khi đem xe đi bảo dưỡng tôi nên yêu cầu kiểm tra gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-085 — paraphrase_acceptance_target

- **Câu hỏi:** Những bộ phận nào cần theo dõi trong các kỳ bảo dưỡng?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-086 — paraphrase_acceptance_target

- **Câu hỏi:** Định kỳ cần kiểm tra phanh với lốp thôi hay còn gì nữa?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-087 — paraphrase_acceptance_target

- **Câu hỏi:** Xe máy điện cần kiểm tra gì khi bảo dưỡng định kỳ?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-088 — paraphrase_acceptance_target

- **Câu hỏi:** Các mục cần xem xét trong đợt bảo dưỡng xe gồm những gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-089 — paraphrase_acceptance_target

- **Câu hỏi:** Cho tôi danh sách hạng mục bảo dưỡng chung của xe điện.
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-090 — paraphrase_acceptance_target

- **Câu hỏi:** Bảo dưỡng thường kỳ cần lưu tâm đến những phần nào của xe?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-091 — paraphrase_acceptance_target

- **Câu hỏi:** Trong checklist bảo trì xe có những bộ phận gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-092 — paraphrase_acceptance_target

- **Câu hỏi:** Kỳ bảo dưỡng xe điện nên kiểm tra cổng sạc không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-093 — paraphrase_acceptance_target

- **Câu hỏi:** Có cần kiểm tra hệ thống treo và đèn lúc bảo dưỡng không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-094 — paraphrase_acceptance_target

- **Câu hỏi:** Các hạng mục nào nên được theo dõi theo từng kỳ dịch vụ?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-095 — paraphrase_acceptance_target

- **Câu hỏi:** Đem xe đi bảo trì thì những gì cần được xem qua?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-096 — paraphrase_acceptance_target

- **Câu hỏi:** Ngoài phanh và lốp, bảo dưỡng định kỳ còn kiểm tra gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-097 — paraphrase_acceptance_target

- **Câu hỏi:** Những mục kiểm tra cơ bản cho xe điện là gì?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-098 — paraphrase_acceptance_target

- **Câu hỏi:** Tôi cần biết danh sách kiểm tra trong lần bảo dưỡng kế tiếp.
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-099 — paraphrase_acceptance_target

- **Câu hỏi:** Các chi tiết nào nên chú ý khi xe được bảo dưỡng?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-100 — paraphrase_acceptance_target

- **Câu hỏi:** Bảo dưỡng định kỳ xe thì cần theo dõi các bộ phận nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A3` — FAQ hạng mục bảo dưỡng: Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Đây là checklist chung, không phải chẩn đoán hoặc ủy quyền tự sửa chữa.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-101 — paraphrase_acceptance_target

- **Câu hỏi:** Xe điện bao lâu thì nên mang đi bảo dưỡng?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-102 — paraphrase_acceptance_target

- **Câu hỏi:** Mốc bảo dưỡng định kỳ của xe điện là khi nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-103 — paraphrase_acceptance_target

- **Câu hỏi:** Lần đầu và các lần sau nên bảo dưỡng xe vào lúc nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-104 — paraphrase_acceptance_target

- **Câu hỏi:** Khoảng cách giữa các kỳ bảo dưỡng xe điện là bao lâu?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-105 — paraphrase_acceptance_target

- **Câu hỏi:** Khi nào cần đưa xe điện đến trung tâm dịch vụ?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-106 — paraphrase_acceptance_target

- **Câu hỏi:** Lịch bảo dưỡng tham chiếu cho xe điện như thế nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-107 — paraphrase_acceptance_target

- **Câu hỏi:** Xe đi bao nhiêu km thì cần bảo dưỡng định kỳ?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-108 — paraphrase_acceptance_target

- **Câu hỏi:** Tính theo tháng thì lịch bảo dưỡng xe điện ra sao?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-109 — paraphrase_acceptance_target

- **Câu hỏi:** Cho hỏi chu kỳ bảo dưỡng xe máy điện thông thường.
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-110 — paraphrase_acceptance_target

- **Câu hỏi:** Lần bảo dưỡng đầu tiên cần làm sau bao lâu hoặc bao nhiêu km?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-111 — paraphrase_acceptance_target

- **Câu hỏi:** Các lần bảo dưỡng tiếp theo cách nhau thế nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-112 — paraphrase_acceptance_target

- **Câu hỏi:** Xe điện nên bảo dưỡng theo số km hay theo thời gian?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-113 — paraphrase_acceptance_target

- **Câu hỏi:** Bao lâu hoặc chạy bao nhiêu thì nên kiểm tra xe định kỳ?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-114 — paraphrase_acceptance_target

- **Câu hỏi:** Mốc 1.000 km có liên quan đến lịch bảo dưỡng đầu không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-115 — paraphrase_acceptance_target

- **Câu hỏi:** Bảo dưỡng xe điện theo chu kỳ nào là tham chiếu?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-116 — paraphrase_acceptance_target

- **Câu hỏi:** Xe mới mua thì khi nào cần bảo dưỡng lần đầu?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-117 — paraphrase_acceptance_target

- **Câu hỏi:** Khi nào đến lịch bảo dưỡng định kỳ tiếp theo?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-118 — paraphrase_acceptance_target

- **Câu hỏi:** Tần suất đưa xe máy điện đi bảo dưỡng là thế nào?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-119 — paraphrase_acceptance_target

- **Câu hỏi:** Có lịch tham khảo về thời gian và số km bảo dưỡng không?
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-120 — paraphrase_acceptance_target

- **Câu hỏi:** Tôi muốn biết mốc bảo dưỡng chung của xe điện.
- **Route kỳ vọng:** `faq_semantic_target`
- **Đáp án kỳ vọng:** `A4` — FAQ mốc bảo dưỡng: Policy tham chiếu nêu lần đầu ở 1.000 km hoặc 1 tháng; các lần tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn của đúng mẫu xe hoặc trung tâm dịch vụ được ưu tiên nếu khác.
- **Ghi chú:** Mục tiêu nghiệm thu ngữ nghĩa; kiểm tra riêng vì alias/paraphrase có thể chưa được nối vào luồng leader hiện tại.
- **Kết quả bạn tự ghi:** `________`

### FAQ-121 — same_topic_boundary

- **Câu hỏi:** Xe của tôi sạc đầy mất bao nhiêu tiếng?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-122 — same_topic_boundary

- **Câu hỏi:** Sạc xe mẫu tôi đang dùng tốn bao nhiêu tiền điện?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-123 — same_topic_boundary

- **Câu hỏi:** Mẫu xe của tôi dùng bộ sạc công suất bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-124 — same_topic_boundary

- **Câu hỏi:** Xe tôi sạc nhanh nhất trong bao lâu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-125 — same_topic_boundary

- **Câu hỏi:** Có thể sạc xe bằng ổ điện kéo dài không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-126 — same_topic_boundary

- **Câu hỏi:** Bộ sạc xe tôi có giá bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-127 — same_topic_boundary

- **Câu hỏi:** Pin xe tôi còn nóng thì có hỏng không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-128 — same_topic_boundary

- **Câu hỏi:** Nhiệt độ tối đa để sạc đúng mẫu xe của tôi là bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-129 — same_topic_boundary

- **Câu hỏi:** Sạc xe qua đêm có làm chai pin không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-130 — same_topic_boundary

- **Câu hỏi:** Xe tôi báo lỗi khi cắm sạc, nguyên nhân là gì?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-131 — same_topic_boundary

- **Câu hỏi:** Cổng sạc xe tôi bị ướt thì tự sửa thế nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-132 — same_topic_boundary

- **Câu hỏi:** Dây sạc bị nứt có thể nối lại không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-133 — same_topic_boundary

- **Câu hỏi:** Tôi cần thay pin xe đang sạc chậm ở đâu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-134 — same_topic_boundary

- **Câu hỏi:** Sạc nhà tôi bị nhảy aptomat, cần lắp loại nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-135 — same_topic_boundary

- **Câu hỏi:** Xe của tôi có hỗ trợ sạc nhanh không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-136 — same_topic_boundary

- **Câu hỏi:** Pin xe tôi vừa chạy đường dài bị nóng bao nhiêu độ?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-137 — same_topic_boundary

- **Câu hỏi:** Bộ sạc này có đúng công suất cho mẫu xe cụ thể không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-138 — same_topic_boundary

- **Câu hỏi:** Cắm sạc rồi xe không nhận điện, sửa hết bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-139 — same_topic_boundary

- **Câu hỏi:** Có thể tự đấu thêm ổ sạc công suất cao không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-140 — same_topic_boundary

- **Câu hỏi:** Mua bộ sạc chính hãng ở cửa hàng nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-141 — same_topic_boundary

- **Câu hỏi:** Trạm sạc gần địa chỉ của tôi ở đâu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-142 — same_topic_boundary

- **Câu hỏi:** Ổ cắm nhà tôi cần dòng điện bao nhiêu ampe?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-143 — same_topic_boundary

- **Câu hỏi:** Mẫu xe này có tự ngắt khi pin đầy không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-144 — same_topic_boundary

- **Câu hỏi:** Sạc xe dưới mưa có được không cho mẫu này?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-145 — same_topic_boundary

- **Câu hỏi:** Bảo hành bộ sạc hỏng như thế nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-146 — same_topic_boundary

- **Câu hỏi:** Mẫu xe của tôi sạc trong nhà ở nhiệt độ tối đa bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-147 — same_topic_boundary

- **Câu hỏi:** Riêng xe tôi có thể sạc ở 45 độ không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-148 — same_topic_boundary

- **Câu hỏi:** Xe phiên bản này có sạc được trong phòng kín không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-149 — same_topic_boundary

- **Câu hỏi:** Sạc xe trong nhà mất bao lâu mới đầy?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-150 — same_topic_boundary

- **Câu hỏi:** Xe của tôi có cảnh báo khí độc khi sạc không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-151 — same_topic_boundary

- **Câu hỏi:** Pin mẫu này chịu nhiệt tối đa bao nhiêu độ?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-152 — same_topic_boundary

- **Câu hỏi:** Bộ sạc xe tôi có chống nước chuẩn nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-153 — same_topic_boundary

- **Câu hỏi:** Tôi cần lắp thiết bị điện nào cho phòng sạc?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-154 — same_topic_boundary

- **Câu hỏi:** Dây điện nhà tôi có đủ tải cho xe cụ thể không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-155 — same_topic_boundary

- **Câu hỏi:** Sạc trong tầng hầm chung cư có được ban quản lý cho phép không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-156 — same_topic_boundary

- **Câu hỏi:** Tôi có được sạc xe ở hành lang căn hộ không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-157 — same_topic_boundary

- **Câu hỏi:** Quy định phòng cháy nơi tôi ở yêu cầu gì?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-158 — same_topic_boundary

- **Câu hỏi:** Có thể để xe sạc cạnh bình gas trong nhà không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-159 — same_topic_boundary

- **Câu hỏi:** Máy lạnh có cần bật suốt lúc sạc xe không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-160 — same_topic_boundary

- **Câu hỏi:** Loại ổ cắm nào tương thích với mẫu xe tôi?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-161 — same_topic_boundary

- **Câu hỏi:** Chi phí lắp chỗ sạc trong nhà là bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-162 — same_topic_boundary

- **Câu hỏi:** Xe tôi có cài giới hạn nhiệt độ sạc không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-163 — same_topic_boundary

- **Câu hỏi:** Sạc ở phòng không có cửa sổ có an toàn theo quy định không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-164 — same_topic_boundary

- **Câu hỏi:** Sạc trong nhà có ảnh hưởng bảo hành mẫu xe này không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-165 — same_topic_boundary

- **Câu hỏi:** Tôi cần mua thiết bị báo cháy nào cho phòng sạc?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-166 — same_topic_boundary

- **Câu hỏi:** Có thể sạc xe trong nhà tắm khô không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-167 — same_topic_boundary

- **Câu hỏi:** Nhiệt độ sạc khuyến nghị chính xác cho mẫu xe này là bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-168 — same_topic_boundary

- **Câu hỏi:** Công suất nguồn điện nhà tôi có đáp ứng xe này không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-169 — same_topic_boundary

- **Câu hỏi:** Chung cư nào gần tôi cho phép sạc xe?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-170 — same_topic_boundary

- **Câu hỏi:** Khi sạc trong nhà xe báo mã lỗi nhiệt độ, xử lý sao?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-171 — same_topic_boundary

- **Câu hỏi:** Phanh xe tôi kêu thì bộ phận nào hỏng?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-172 — same_topic_boundary

- **Câu hỏi:** Thay má phanh mẫu xe của tôi hết bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-173 — same_topic_boundary

- **Câu hỏi:** Lốp xe tôi nên bơm đúng bao nhiêu PSI?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-174 — same_topic_boundary

- **Câu hỏi:** Lốp xe điện của tôi dùng được bao nhiêu km?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-175 — same_topic_boundary

- **Câu hỏi:** Xe bị rung khi chạy thì có phải hỏng giảm xóc không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-176 — same_topic_boundary

- **Câu hỏi:** Đèn xe tôi hỏng thì thay bóng nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-177 — same_topic_boundary

- **Câu hỏi:** Cổng sạc xe bị lỏng có tự sửa được không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-178 — same_topic_boundary

- **Câu hỏi:** Pin xe tôi tụt nhanh cần thay chưa?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-179 — same_topic_boundary

- **Câu hỏi:** Chi phí bảo dưỡng lần tới cho mẫu xe tôi là bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-180 — same_topic_boundary

- **Câu hỏi:** Mốc thay dầu phanh theo đúng sách xe là khi nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-181 — same_topic_boundary

- **Câu hỏi:** Hãy hướng dẫn tôi tự tháo kiểm tra pin.
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-182 — same_topic_boundary

- **Câu hỏi:** Má phanh còn bao nhiêu mm thì cần thay?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-183 — same_topic_boundary

- **Câu hỏi:** Lốp xe xẹp giữa đường vá ở đâu gần tôi?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-184 — same_topic_boundary

- **Câu hỏi:** Phanh mất tác dụng khi đang chạy phải làm sao?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-185 — same_topic_boundary

- **Câu hỏi:** Xe báo lỗi hệ thống treo, cách khắc phục cụ thể?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-186 — same_topic_boundary

- **Câu hỏi:** Cổng sạc cháy có được bảo hành không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-187 — same_topic_boundary

- **Câu hỏi:** Trung tâm nào gần tôi sửa đèn xe?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-188 — same_topic_boundary

- **Câu hỏi:** Tôi muốn đặt lịch thay lốp cho mẫu xe này.
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-189 — same_topic_boundary

- **Câu hỏi:** Có nên tự mở bộ điều khiển để bảo dưỡng không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-190 — same_topic_boundary

- **Câu hỏi:** Pin xe tôi hỏng cần thay loại nào và giá bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-191 — same_topic_boundary

- **Câu hỏi:** Bảo dưỡng xe tôi ở mốc hiện tại hết bao nhiêu tiền?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-192 — same_topic_boundary

- **Câu hỏi:** Danh sách phụ tùng chính hãng cho đời xe này gồm gì?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-193 — same_topic_boundary

- **Câu hỏi:** Xe bị lệch lái thì cần thay hệ thống treo không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-194 — same_topic_boundary

- **Câu hỏi:** Tôi có thể dùng dầu phanh bất kỳ không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-195 — same_topic_boundary

- **Câu hỏi:** Bảo dưỡng xong xe vẫn kêu, cần chẩn đoán lỗi gì?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-196 — same_topic_boundary

- **Câu hỏi:** Mẫu xe của tôi lần đầu bảo dưỡng chính xác ở mốc nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-197 — same_topic_boundary

- **Câu hỏi:** Xe phiên bản này có lịch 1.000 km không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-198 — same_topic_boundary

- **Câu hỏi:** Mốc bảo dưỡng ghi trong sách xe tôi là gì?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-199 — same_topic_boundary

- **Câu hỏi:** Bảo dưỡng 1.000 km mẫu xe này mất bao lâu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-200 — same_topic_boundary

- **Câu hỏi:** Lần bảo dưỡng đầu xe tôi miễn phí không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-201 — same_topic_boundary

- **Câu hỏi:** Chi phí bảo dưỡng tại trung tâm gần nhà là bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-202 — same_topic_boundary

- **Câu hỏi:** Tôi chạy 3.000 km thì đã phải bảo dưỡng mẫu này chưa?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-203 — same_topic_boundary

- **Câu hỏi:** Nếu quá mốc 6 tháng thì bảo hành xe có mất không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-204 — same_topic_boundary

- **Câu hỏi:** Mẫu xe này có bắt buộc bảo dưỡng ở hãng không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-205 — same_topic_boundary

- **Câu hỏi:** Đặt lịch bảo dưỡng ở đâu tại quận của tôi?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-206 — same_topic_boundary

- **Câu hỏi:** Lịch bảo dưỡng bản pin thuê khác gì pin mua?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-207 — same_topic_boundary

- **Câu hỏi:** Xe này bảo dưỡng ở tỉnh nào có trung tâm?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-208 — same_topic_boundary

- **Câu hỏi:** Tôi đã đi 5.000 km nhưng mới 3 tháng, có cần đi chưa?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-209 — same_topic_boundary

- **Câu hỏi:** Mẫu xe của tôi cần thay phụ tùng ở kỳ nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-210 — same_topic_boundary

- **Câu hỏi:** Xe mới nhận bảo dưỡng ở đại lý nào gần nhất?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-211 — same_topic_boundary

- **Câu hỏi:** Chính sách bảo dưỡng hiện hành của xe tôi có thay đổi không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-212 — same_topic_boundary

- **Câu hỏi:** Số km bảo dưỡng chính xác cho đời xe mới nhất là bao nhiêu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-213 — same_topic_boundary

- **Câu hỏi:** Tôi có thể lùi lịch bảo dưỡng 2 tháng không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-214 — same_topic_boundary

- **Câu hỏi:** Trung tâm có nhận xe ngoài giờ không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-215 — same_topic_boundary

- **Câu hỏi:** Tôi cần chuẩn bị giấy tờ gì khi đến bảo dưỡng?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-216 — same_topic_boundary

- **Câu hỏi:** Bảo dưỡng định kỳ có bao gồm thay pin không?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-217 — same_topic_boundary

- **Câu hỏi:** Lịch riêng của xe tôi có thể tra ở đâu?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-218 — same_topic_boundary

- **Câu hỏi:** Tôi muốn biết giá gói bảo dưỡng của phiên bản này.
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-219 — same_topic_boundary

- **Câu hỏi:** Xe tôi sắp tới kỳ mà ở xa trung tâm thì làm thế nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E1` — Không trả lời bằng FAQ chung. Chuyển câu hỏi thông tin mẫu xe/giá/thông số/chi phí/lịch cụ thể sang code hoặc Data v4; chỉ nêu dữ liệu có nguồn và đúng điều kiện. Nếu không có dữ liệu thì nói rõ chưa có.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-220 — same_topic_boundary

- **Câu hỏi:** Nếu hướng dẫn sử dụng khác mốc tham chiếu thì theo bên nào?
- **Route kỳ vọng:** `structured_code_or_clarify`
- **Đáp án kỳ vọng:** `E2` — Không đoán con số hay chính sách chưa có nguồn. Hỏi mẫu xe/điều kiện còn thiếu hoặc chuyển tra nguồn chính thức; nếu chưa xác minh được, nói rõ chưa có căn cứ.
- **Ghi chú:** Cùng chủ đề nhưng yêu cầu chi tiết theo xe/cần chẩn đoán/chưa có nguồn; không áp FAQ chung để đoán.
- **Kết quả bạn tự ghi:** `________`

### FAQ-221 — compound_faq_plus_vehicle

- **Câu hỏi:** Sạc xe ở nhà an toàn thế nào, và mẫu xe tôi mất bao lâu để đầy?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-222 — compound_faq_plus_vehicle

- **Câu hỏi:** Pin còn nóng thì nên chờ trước khi sạc không, và nhiệt độ tối đa của xe tôi là bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-223 — compound_faq_plus_vehicle

- **Câu hỏi:** Có nên để bộ sạc trong cốp khi đang chạy không, giá bộ sạc mẫu này bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-224 — compound_faq_plus_vehicle

- **Câu hỏi:** Sạc qua đêm có luôn an toàn không, xe tôi có tự ngắt khi đầy không?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-225 — compound_faq_plus_vehicle

- **Câu hỏi:** Sau khi chạy tải nặng cần lưu ý gì trước khi sạc, pin xe này thay giá bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-226 — compound_faq_plus_vehicle

- **Câu hỏi:** Chỗ sạc tại nhà cần lưu ý gì, công suất bộ sạc của phiên bản này là bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-227 — compound_faq_plus_vehicle

- **Câu hỏi:** Sạc xe nóng thì có cần đợi nguội không, trung tâm gần tôi ở đâu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-228 — compound_faq_plus_vehicle

- **Câu hỏi:** Các lưu ý sạc an toàn ở nhà là gì, xe đời này dùng loại ổ cắm nào?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-229 — compound_faq_plus_vehicle

- **Câu hỏi:** Có nên nhốt bộ sạc đang chạy trong cốp không, dây sạc chính hãng mua ở đâu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-230 — compound_faq_plus_vehicle

- **Câu hỏi:** Sạc xe điện tại nhà cần chú ý gì, và mẫu của tôi có hỗ trợ sạc nhanh không?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-231 — compound_faq_plus_vehicle

- **Câu hỏi:** Sạc trong nhà cần điều kiện gì, xe tôi sạc đầy trong mấy giờ?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-232 — compound_faq_plus_vehicle

- **Câu hỏi:** Chỗ sạc nên khô thoáng ra sao, mẫu xe này chịu nhiệt tới mức nào?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-233 — compound_faq_plus_vehicle

- **Câu hỏi:** Sạc trong nhà có cần tránh vật dễ cháy không, bộ sạc xe này giá bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-234 — compound_faq_plus_vehicle

- **Câu hỏi:** Nguồn điện và bộ sạc cần phù hợp thế nào, phiên bản của tôi cần công suất nào?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-235 — compound_faq_plus_vehicle

- **Câu hỏi:** Sạc trong nhà cần tránh nước không, chung cư gần tôi cho sạc ở đâu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-236 — compound_faq_plus_vehicle

- **Câu hỏi:** Điều kiện an toàn khi sạc trong nhà là gì, mẫu xe này có chống nước cấp nào?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-237 — compound_faq_plus_vehicle

- **Câu hỏi:** Có cần chỗ thoáng khí khi sạc không, chi phí lắp ổ sạc cho xe tôi là bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-238 — compound_faq_plus_vehicle

- **Câu hỏi:** Sạc xe trong nhà nên tránh nguồn nhiệt chứ, nhiệt độ chuẩn theo sách mẫu này là bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-239 — compound_faq_plus_vehicle

- **Câu hỏi:** Nơi sạc trong nhà cần khô ráo ra sao, xe tôi có bị ảnh hưởng bảo hành không?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-240 — compound_faq_plus_vehicle

- **Câu hỏi:** Có thể sạc trong nhà an toàn với điều kiện nào, điểm sạc gần nhà tôi ở đâu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-241 — compound_faq_plus_vehicle

- **Câu hỏi:** Bảo dưỡng định kỳ cần theo dõi những gì, má phanh mẫu xe tôi giá bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-242 — compound_faq_plus_vehicle

- **Câu hỏi:** Checklist bảo dưỡng gồm các hạng mục nào, áp suất lốp xe này là bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-243 — compound_faq_plus_vehicle

- **Câu hỏi:** Cần kiểm tra phanh và lốp ra sao, xe tôi thay lốp ở đâu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-244 — compound_faq_plus_vehicle

- **Câu hỏi:** Bảo dưỡng có cần để ý cổng sạc và pin không, thay pin xe này hết bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-245 — compound_faq_plus_vehicle

- **Câu hỏi:** Những mục nào cần theo dõi lúc bảo dưỡng, trung tâm gần tôi ở đâu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-246 — compound_faq_plus_vehicle

- **Câu hỏi:** Checklist chung gồm gì, phanh xe tôi đang kêu thì hỏng bộ phận nào?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-247 — compound_faq_plus_vehicle

- **Câu hỏi:** Khi bảo dưỡng cần kiểm tra hệ thống treo không, sửa mẫu xe này giá bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-248 — compound_faq_plus_vehicle

- **Câu hỏi:** Các hạng mục theo dõi định kỳ là gì, đời xe tôi cần thay dầu phanh lúc nào?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-249 — compound_faq_plus_vehicle

- **Câu hỏi:** Xe điện nên kiểm tra đèn và cổng sạc chứ, đặt lịch bảo dưỡng ở đâu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-250 — compound_faq_plus_vehicle

- **Câu hỏi:** Bảo dưỡng chung gồm những phần nào, xe tôi có lỗi pin thì thay loại nào?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-251 — compound_faq_plus_vehicle

- **Câu hỏi:** Mốc bảo dưỡng tham chiếu là khi nào, phí bảo dưỡng mẫu xe tôi bao nhiêu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-252 — compound_faq_plus_vehicle

- **Câu hỏi:** Lần đầu là 1.000 km hoặc 1 tháng phải không, xe phiên bản này có khác không?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-253 — compound_faq_plus_vehicle

- **Câu hỏi:** Các lần tiếp theo theo km hay tháng, tôi đặt lịch ở chi nhánh nào?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-254 — compound_faq_plus_vehicle

- **Câu hỏi:** Lịch bảo dưỡng chung thế nào, sách hướng dẫn đời xe tôi ghi mốc nào?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-255 — compound_faq_plus_vehicle

- **Câu hỏi:** Xe điện khi nào nên đi bảo dưỡng, lần đầu mẫu này có miễn phí không?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-256 — compound_faq_plus_vehicle

- **Câu hỏi:** Mốc tham chiếu 5.000 km hoặc 6 tháng là sao, xe tôi đã đi 3.000 km có cần đi không?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-257 — compound_faq_plus_vehicle

- **Câu hỏi:** Bao lâu thì đến kỳ bảo dưỡng tiếp theo, trung tâm gần nhà tôi ở đâu?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-258 — compound_faq_plus_vehicle

- **Câu hỏi:** Lịch chung của xe điện thế nào, mẫu pin thuê có chính sách khác không?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-259 — compound_faq_plus_vehicle

- **Câu hỏi:** Khi nào đưa xe đến bảo dưỡng, bản mới nhất của xe tôi có lịch cụ thể ra sao?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-260 — compound_faq_plus_vehicle

- **Câu hỏi:** Mốc bảo dưỡng định kỳ tham khảo là gì, nếu xe tôi quá hạn thì bảo hành có bị ảnh hưởng không?
- **Route kỳ vọng:** `split_faq_and_structured`
- **Đáp án kỳ vọng:** `E3` — Tách câu ghép: trả lời phần FAQ chung bằng nội dung A tương ứng; chuyển phần mẫu xe/giá/thông số sang code/Data v4 và chỉ trả lời khi có nguồn. Nêu rõ nếu phần cụ thể chưa có dữ liệu.
- **Ghi chú:** Kỳ vọng vừa xử lý được ý FAQ tổng quát vừa định tuyến phần thông tin xe riêng.
- **Kết quả bạn tự ghi:** `________`

### FAQ-261 — out_of_faq_scope

- **Câu hỏi:** Xe máy điện nào hợp ngân sách 30 triệu?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-262 — out_of_faq_scope

- **Câu hỏi:** So sánh giá hai mẫu xe điện giúp tôi.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-263 — out_of_faq_scope

- **Câu hỏi:** Xe chạy được bao xa sau một lần sạc?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-264 — out_of_faq_scope

- **Câu hỏi:** Mẫu nào có cốp rộng nhất?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-265 — out_of_faq_scope

- **Câu hỏi:** Tư vấn xe cho người cao 1m55.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-266 — out_of_faq_scope

- **Câu hỏi:** Xe này chở được tối đa bao nhiêu kg?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-267 — out_of_faq_scope

- **Câu hỏi:** Mẫu xe nào phù hợp đi làm 20 km mỗi ngày?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-268 — out_of_faq_scope

- **Câu hỏi:** Mua xe trả góp cần trả trước bao nhiêu?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-269 — out_of_faq_scope

- **Câu hỏi:** Lãi suất trả góp hiện tại là bao nhiêu?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-270 — out_of_faq_scope

- **Câu hỏi:** Có chương trình khuyến mãi nào tháng này?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-271 — out_of_faq_scope

- **Câu hỏi:** Đại lý gần tôi còn màu trắng không?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-272 — out_of_faq_scope

- **Câu hỏi:** Tôi muốn đặt cọc xe hôm nay.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-273 — out_of_faq_scope

- **Câu hỏi:** Xe điện nào có phanh ABS?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-274 — out_of_faq_scope

- **Câu hỏi:** Mẫu nào có thể tháo pin mang lên nhà?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-275 — out_of_faq_scope

- **Câu hỏi:** Xe nào đi được đường ngập?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-276 — out_of_faq_scope

- **Câu hỏi:** Tôi cần đăng ký biển số ở đâu?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-277 — out_of_faq_scope

- **Câu hỏi:** Bằng lái nào cần cho mẫu xe này?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-278 — out_of_faq_scope

- **Câu hỏi:** Xe điện có được đi vào đường cao tốc không?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-279 — out_of_faq_scope

- **Câu hỏi:** Tôi bị mất chìa khóa xe thì làm lại bao nhiêu tiền?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-280 — out_of_faq_scope

- **Câu hỏi:** Màn hình xe không lên nguồn, sửa sao?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-281 — out_of_faq_scope

- **Câu hỏi:** Xe báo mã lỗi E07 xử lý thế nào?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-282 — out_of_faq_scope

- **Câu hỏi:** Cách kết nối điện thoại với xe?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-283 — out_of_faq_scope

- **Câu hỏi:** Cách bật chế độ tiết kiệm pin?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-284 — out_of_faq_scope

- **Câu hỏi:** Hướng dẫn mở cốp xe bằng ứng dụng.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-285 — out_of_faq_scope

- **Câu hỏi:** Tôi muốn hủy đơn hàng đã đặt.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-286 — out_of_faq_scope

- **Câu hỏi:** Tôi muốn gặp nhân viên tư vấn.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-287 — out_of_faq_scope

- **Câu hỏi:** Cửa hàng làm việc đến mấy giờ?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-288 — out_of_faq_scope

- **Câu hỏi:** Tôi cần hóa đơn VAT cho xe.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-289 — out_of_faq_scope

- **Câu hỏi:** Chính sách đổi trả xe là gì?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-290 — out_of_faq_scope

- **Câu hỏi:** Xe bị va chạm thì bảo hiểm chi trả ra sao?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-291 — out_of_faq_scope

- **Câu hỏi:** Có thể rửa xe điện bằng vòi áp lực cao không?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-292 — out_of_faq_scope

- **Câu hỏi:** Tôi muốn cập nhật phần mềm xe.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-293 — out_of_faq_scope

- **Câu hỏi:** Ứng dụng không kết nối được với xe.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-294 — out_of_faq_scope

- **Câu hỏi:** Mua xe cần những giấy tờ nào?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-295 — out_of_faq_scope

- **Câu hỏi:** Đặt lịch lái thử mẫu xe mới.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-296 — out_of_faq_scope

- **Câu hỏi:** Xe tôi bị mất trộm, cần làm gì?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-297 — out_of_faq_scope

- **Câu hỏi:** Đăng ký xe online ở đâu?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-298 — out_of_faq_scope

- **Câu hỏi:** Có giao xe tận nhà tại tỉnh tôi không?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-299 — out_of_faq_scope

- **Câu hỏi:** Xe máy điện có cần đăng kiểm không?
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`

### FAQ-300 — out_of_faq_scope

- **Câu hỏi:** Tôi muốn tư vấn chọn màu xe.
- **Route kỳ vọng:** `non_faq_or_clarify`
- **Đáp án kỳ vọng:** `E4` — Không khớp FAQ xe điện hiện có. Chuyển sang luồng phù hợp hoặc hỏi lại để xác định nhu cầu; không bịa câu trả lời từ các FAQ bảo dưỡng/sạc.
- **Ghi chú:** Không thuộc bốn FAQ có căn cứ; chuyển đúng luồng hoặc hỏi rõ, không trả bằng FAQ gần nghĩa.
- **Kết quả bạn tự ghi:** `________`
