# Sửa câu “xe nào rẻ nhất” — 2026-10-11

## Lỗi và yêu cầu

Log người dùng có Jev related, planner tạo list(field=price_vnd), bị validator chặn vì list/recommend không chọn fact field. Hợp đồng chưa có phép chọn cực trị, nên fallback không thể trả đáp án mặc dù catalog có giá. Đã đọc WORK_STATUS và code hiện tại; sửa phép chọn giá từ nguồn, giữ FAQ xã giao để sau.

## Triển khai và tự phản biện

- contract.py thêm minimum/maximum; providers.py hướng planner dùng hai operation với field=price_vnd, không tự chọn xe thắng. Review nhận selection/verified_price_models do code tính.
- planner.py xác minh dấu hiệu cực trị đúng chiều, giữ phạm vi xe được nêu và điều kiện tiền/pin như trước. Chặn list bỏ yêu cầu rẻ nhất, maximum cho câu rẻ nhất, cực trị field khác/phủ định, unknown vehicle/named scope chưa xác minh. Nhận dạng câu và tên lạ còn hữu hạn, không tuyên bố hiểu mọi cách nói.
- executor.py lấy giá active có nguồn đúng điều kiện, chọn min/max bằng số; giữ mọi đồng giá. Giá0/thiếu/không hữu hạn không trở thành xe rẻ nhất. Không nêu vùng thì chỉ xét provenance location=national; vùng rõ giữ bộ lọc. Không đòi field location thật phải có chữ national khi offer bỏ trống nhưng contract xác định mặc định national.
- logic.py trả header rõ phạm vi giá xác minh và facts có nguồn, giữ context mới; không biến cực trị thành recommendation theo lương hay list preview. FAQ admission/canonical vẫn không hỗ trợ phép này, không lưu thiếu source hoặc kịch bản mới vào FAQ.

## Kiểm đầu và sửa lại

5tests đầu2failures/3errors: chưa có operation, unfiltered list bỏ sót cực trị, runtime unresolved. Sau thêm operation còn1failure do status thiếu giá bị needs_info khi không có entity; sửa extrema không yêu cầu một mẫu xe trước tìm toàn catalog.

Tự phản biện thêm tie/region/type/named/unknown scope. Lần ép location=national vào DataSource filter làm3failures vì offer hiện có location trống hợp lệ theo mặc định; đổi sang kiểm actual conditions sau lookup. Thêm2ca cuối, suite348 còn1failure vì parser không nhận tên lạ trong “xe Honda nào rẻ nhất”; bổ sung gate named scope chung, không hardcode thương hiệu hay đáp án. Output đỏ quan sát trong phiên; artifacts final ghi lượt cuối thật.

## Test cuối và kết quả

Python bundled, UTF8=1, TEMP/TMP=chat_cli_lab/tests. unittest discover test_price_extrema.py và toàn tests/acceptance; kết quả10/10riêng,348/348unit,62/62acceptance,0failure/error. Kiểm giá thấp/cao, giữ đúng chiều, không nguồn, runtime/writer, đồng giá, scope xe cụ thể, chưa gồm pin, vùng và thương hiệu lạ. Fixtures thay đổi giá/vùng chỉ trên deepcopy, không sửa Data v4.

Ví dụ controlled “xe nào rẻ nhất”: Amio và Amio S, giá mua gồm pin11.600.000VNĐ, mỗi fact có nguồn, scope dữ liệu được nêu rõ. Đây là nguồn catalog hiện tại, không kiểm giá thị trường. [Summary](price_extrema_checks/summary.json), targeted/tests/acceptance_final.json/txt, [output controlled](price_extrema_checks/controlled_example.json).

Không gọi API câu mới ngoài5baseline đã được duyệt, không dùng live5/5cũ để xác nhận planner hiểu phép mới. Data/.env chỉ đọc, FAQ RAM; không branch/stash/commit/push. Cực trị chỉ giá; các cách nói khác/điều kiện chưa hỗ trợ phải qua guard, không tự trả danh sách mọi xe. README/DATA_CONTRACT và WORK_STATUS cập nhật, dừng sau sửa này.
