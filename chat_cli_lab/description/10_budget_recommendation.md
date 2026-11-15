# 10 — Gợi ý xe theo ngân sách mua

**Ngày:** 2026-10-11, Asia/Bangkok. **Trạng thái:** hoàn thành riêng phần 10; dừng trước phần 11. Chỉ test riêng theo yêu cầu áp dụng từ phần 08; test chung để sau.

## Nhật ký thực hiện

1. Đọc WORK_STATUS trước, kiểm spec/task/description/AGENT, Task 7 trong kế hoạch và code phần 09. Bộ lọc cũ yêu cầu cả giá và range dù người dùng chỉ cho ngân sách; `_recommend` cũ còn có nhánh liệt kê khi thiếu ngân sách. Executor mới chưa thực thi recommend.
2. Thêm `budget.py` kiểm trần mua xe nguyên VND dương và operator `<`/`<=`, vai trò ngân sách rõ hoặc ngân sách phiên đã xác nhận. Thu nhập/trả trước/góp tháng không được lấy làm trần. Số tiền đứng riêng chưa có ngữ cảnh hỏi ngân sách được hỏi lại; trả góp chuyển câu thiếu điều khoản phần 11. Giá lăn bánh/ưu đãi/chưa gồm pin được hỏi rõ, không lấy giá catalog thay điều kiện đó.
3. Thêm `DataSource.budget_prices` lọc xe active bằng giá mua gồm pin có nguồn/còn hiệu lực; kiểm số giá nguyên dương, vùng/cấu hình pin, entity yêu cầu trước giới hạn số kết quả. Sắp xếp giá rồi ID xác định được; giới hạn hiển thị dùng setting hiện có. Không yêu cầu range khi chỉ lọc theo giá. API recommend cũ cũng chặn ngân sách thiếu/không hợp lệ.
4. Nối recommend vào EvidenceExecutor, tạo fact giá với condition purchase_budget của từng unit. Ngân sách mới cập nhật phiên và được tính lại; reset xóa ngân sách. Đường offline dùng cùng budget_prices/policy và hỏi khi thiếu trần. Code luôn nêu đây là lựa chọn theo giá, chưa đánh giá quãng đường/nhu cầu khác. Thu nhập và khoản trả góp vẫn giữ đúng vai trò trong phiên. Không lưu kết quả vào FAQ.
5. Lời đáp ngắn như “15 triệu” sau câu hỏi xin ngân sách được gắn vai trò do câu chờ xác nhận rồi parse/planner/validator lại; không dùng cách đó cho số tiền đứng riêng ngoài ngữ cảnh. Trần `<` được giữ trong phiên, không đổi thành `<=` khi dùng lại.
6. **Test đầu:** Python bundled `C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`, `PYTHONUTF8=1`, TEMP/TMP trỏ `chat_cli_lab/tests`; lệnh `-m unittest discover -s chat_cli_lab/tests -p test_budget_recommendation.py -v` → **11 đạt, 1 lỗi trong 12 test**. Offline hỏi ngân sách nhưng route vẫn computed và chưa bật recommendation_active, nên lời bổ sung không tiếp tục. Sửa route needs_info/bật phiên gợi ý; chạy lại **12/12 OK**.
7. **Tự phản biện/sửa:** lọc entity/số pin sau giới hạn kết quả có thể bỏ sót xe đúng điều kiện, nên lọc trước giới hạn. Không suy giá vùng từ giá chung hoặc giá khác context từ giá catalog. Đường offline cũng truyền vùng/số pin. Thu hẹp cue “dưới/tối đa” phải gắn với tiền, tránh dùng giới hạn tốc độ làm bằng chứng cho vai trò tiền. Thêm test SQLite/view tách biệt, cấu hình pin bằng fixture chỉ sửa RAM, không có range nhưng có giá vẫn được lựa chọn theo giá.
8. **Test riêng cuối sau thay đổi code cuối:** cùng lệnh/env bước 6 → **15/15 OK**. Bao phủ thiếu ngân sách, 0/âm/bool/số lẻ/mơ hồ, giá đúng/vượt trần, `<`/`<=`, nguồn/loại giá, không xe đủ trần, income/trả trước, chuỗi 8/15/20 triệu, lời bổ sung ngắn, dùng lại/reset, offline, vùng/context/pin và FAQ SQLite/view. Fingerprint Data v4 trước/sau **bằng nhau**. Fake Jev/planner/compose, không gọi API live; không chạy CLI chung/acceptance theo yêu cầu người dùng.

## Đối chiếu spec/task

- Không ngân sách tối đa hợp lệ → hỏi, không liệt kê xe rẻ nhất: đạt cả runtime planner và offline.
- Lương/thu nhập/khoản trả góp không thành ngân sách; âm/0/mơ hồ không gợi ý: đạt qua validator/policy và test.
- Giá gồm pin có nguồn, xe không vượt trần; đổi trần tính lại cùng bộ lọc: đạt; điều kiện trần xuất hiện trong fact EvidenceBundle.
- Chỉ nêu lựa chọn theo giá, không kết luận phù hợp quãng đường: đạt theo nội dung code và test xe thiếu range.
- Không ghi từng kết quả/số tiền vào FAQ: đạt với RAM và SQLite/view tạm.
- Trả góp hỏi thông tin/chuyển phạm vi phần 11: giữ ranh giới, chưa tính hay kết luận duyệt vay.

## Giới hạn và bàn giao

Danh sách bị giới hạn bởi setting `P148_RECOMMEND_MAX_RESULTS`, không phải toàn bộ xe đủ trần. Đây là lọc giá, chưa đánh giá các nhu cầu khác dù đã giữ hồ sơ phiên. Giá theo vùng/context thiếu chứng cứ sẽ không dùng giá chung thay thế. Test riêng không chứng minh hồi quy chung; fixture cũ mô tả bridge hoặc chính sách gợi ý cũ cần đối chiếu trong lượt test chung. Chưa chạy live phần 10. Data v4/.env/FAQ thật không bị sửa; không tạo nhánh, commit hoặc push.

**File sửa/tạo:** `budget.py`, `data_source.py`, `executor.py`, `logic.py`, `clarification.py`, `tests/test_budget_recommendation.py`, `DATA_CONTRACT.md`, `spec/10_budget_recommendation.md`, `task/10_budget_recommendation.md`, `description/10_budget_recommendation.md`, `AGENT.md`, `../WORK_STATUS.md`. Dừng trước phần 11.
