# Sửa catalog trả lời tràn lan — 2026-10-11

## Yêu cầu và nguyên nhân

Người dùng cung cấp log “chào, bạn có những loại xe nào” trả19mẫu,19URLs và writer proposal19parts; yêu cầu sửa trước, FAQ xã giao để sau. Đã đọc WORK_STATUS/AGENT và code. Planner list không field/filter lấy toàn catalog; writer buộc giữ mọi part nên không thể tự tóm tắt. Thiếu tầng trình bày có giới hạn sau kiểm chứng.

## Triển khai

- Thêm catalog_presentation.py: chỉ xử lý một unit list không field/filter/phủ định, grounded, toàn fact catalog; hơn5mẫu mặc định xem nhanh5mẫu. Chọn từ fact có nguồn, ưu tiên prefix tên khác nhau; không nhóm thành dòng xe chưa có metadata, không xếp hạng giá/phù hợp.
- “Liệt kê tất cả/toàn bộ”, “xem đầy đủ/xem hết” trả full. Phủ định “không cần đầy đủ/liệt kê tất cả” không kích hoạt full. Không bỏ kết quả list có filter/câu nhiều ý/danh sách ngắn/lookup một mẫu.
- logic.py chạy presentation sau writer validator và FAQ gate. Bundle/items/nguồn đầy đủ giữ nguyên, không bỏ chứng cứ để rút ngắn. Preview nói rõ tổng số và chưa phải toàn danh sách, mời chọn mẫu hoặc xem đầy đủ.
- main.py trace giữ mode/count/IDs và proposal_summary thay proposal dài ở preview; result JSON không bị sửa. json_data.py xuất presentation.full_answer/full_citations cùng bundle đầy đủ vào lịch sử phiên.

## Test đầu và tự phản biện

7tests đầu:2failures/2errors, tái hiện19citations và thiếu metadata preview/JSON. Sau triển khai7/7đạt. Thêm4tests biên:11tests còn2failures — writer thêm lời dẫn hợp lệ khiến ghép theo text mất nguồn; “không cần đầy đủ” vẫn bị hiểu full. Sửa chọn items theo entity + vị trí fact đã kiểm, không ghép bằng text; xử lý phủ định yêu cầu full cả khi không có động từ xem/liệt kê. Thêm test CLI không lặp ZGoo trong trace preview và không mutate result.

Không sửa gate writer cho phép bỏ fact; không cắt missing/safety qualifier; không tạo FAQ xã giao. Giữ nguồn đầy đủ qua JSON, chỉ hiển thị nguồn của mẫu đang xem. Thay đổi không áp dụng cho offline rule executor lịch sử; không nói đã sửa mọi kiểu trả lời dài.

## Test cuối

Python bundled, PYTHONUTF8=1, TEMP/TMP=chat_cli_lab/tests. Chạy unittest discover riêng test_catalog_presentation.py, toàn tests, toàn acceptance bằng runner ghi JSON/txt ở catalog_presentation_checks.

```powershell
python -B -m unittest discover -s chat_cli_lab/tests -p 'test_catalog_presentation.py' -v
python -B -m unittest discover -s chat_cli_lab/tests -p 'test_*.py' -v
python -B -m unittest discover -s chat_cli_lab/acceptance -p 'test_*.py' -v
```

- Riêng12/12, suite338/338, acceptance62/62;0failure/error.
- Ví dụ controlled đúng câu log: tổng19, xem nhanh Amio/Evo/Feliz2025/Flazz/Kinet kèm5nguồn; followup “Cho xem danh sách đầy đủ” trả19mẫu/19nguồn.
- Invocation xuất ví dụ đầu dùng FAQStore như context manager không hỗ trợ, TypeError sau khi tests đã đạt; sửa try/finally close và xuất lại. Không lỗi runtime sản phẩm.
- Artifacts [summary](catalog_presentation_checks/summary.json), targeted/tests/acceptance_final.json/txt, [hai ví dụ controlled](catalog_presentation_checks/controlled_examples.json). Dùng FAQ RAM, không API. Câu catalog mới chưa nằm trong5ca baseline live đã duyệt nên không gửi API trong lượt này; không dùng số live5/5trước sửa làm kiểm live catalog.

## Giới hạn và bàn giao

Full-request grammar còn hữu hạn. Preview5mẫu là giới hạn hiển thị, không tiêu chí tư vấn; câu nhiều ý/filtered dài vẫn trả đủ để tránh mất yêu cầu. Data v4/.env chỉ đọc, FAQ thật không sửa; không branch/commit/push/stash. README/DATA_CONTRACT và WORK_STATUS cập nhật. Dừng sau sửa trình bày; FAQ xã giao chưa làm theo yêu cầu.
