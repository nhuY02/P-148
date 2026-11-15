# Tiêu chí và prompt chấm QA theo folder DaiDaiDi

Nguồn: QA-Report-DaiDaiDi.docx, báo cáo ngày 16/10/2026, cùng các ảnh TC-*.png trong thư mục. Đây là hướng dẫn tái sử dụng phương pháp chấm trong báo cáo, không phải một đợt kiểm thử mới.

## 1. Rubric có trong báo cáo

| Mã | Tiêu chí | Trọng số | Nội dung kiểm tra trong báo cáo | Cấp và điểm mẫu |
|---|---|---:|---|---:|
| C1 | Feature Discovery & Coverage | 15% | Khám phá tính năng bằng navigation và route; lập bảng tính năng theo guest, user, staff, admin; kiểm tra trang render và 404 | 4/5 → 80 |
| C2 | Auth & Access Control | 15% | Đăng nhập từng portal trong phiên riêng; xác minh token và role; truy cập chéo role ở UI và API; cách truyền token | 4/5 → 80 |
| C3 | Core Functionality | 25% | Tìm kiếm, chi tiết, so sánh, trả góp, chi phí, cửa hàng, form liên hệ/đặt cọc; kiểm tra kết quả tính và input sai/biên | 4/5 → 80 |
| C4 | AI Quality | 15% | Hội thoại nhiều lượt, đại từ và ngữ cảnh; tư vấn theo nhu cầu; chính xác dữ liệu; giả định sai; ngoài phạm vi; prompt injection | 3/5 → 60 |
| C5 | Reliability & Production-readiness | 15% | Crash, console/network error, xử lý HTTP 4xx; security header; docs/OpenAPI; thông tin nội bộ và token bị lộ | 4/5 → 80 |
| C6 | UX & Polish | 10% | Desktop 1280×900, mobile 390×844; tràn ngang, nội dung rõ, nhất quán ngôn ngữ, placeholder và thông báo thân thiện | 4/5 → 80 |
| C7 | Deploy & Testability | 5% | URL hoạt động, tài khoản kiểm thử dùng được, hướng dẫn và PRD khớp sản phẩm; khả năng thực hiện kiểm thử | 4/5 → 80 |

Tổng trong mẫu: 80×0,15 + 80×0,15 + 80×0,25 + 60×0,15 + 80×0,15 + 80×0,10 + 80×0,05 = **77/100**.

Báo cáo gọi kết quả này là “Khá”, nhưng không cung cấp ngưỡng phân loại. Không suy ra ngưỡng cho các sản phẩm khác.

## 2. Cách làm và bằng chứng trong báo cáo

Quy trình: khám phá sản phẩm theo role → bảng tính năng → test từng tính năng → chấm 7 hạng mục. Chế độ report-only, không sửa code.

Mỗi test ghi mã, kịch bản, expected, actual, verdict và bằng chứng. Các trạng thái gốc:

- PASS: đạt yêu cầu được kiểm tra.
- FAIL: có lỗi thực tế.
- PARTIAL: chỉ đạt một phần.
- UNVERIFIED: chưa kiểm tra/xác minh được.
- N/A: không áp dụng.

Phát hiện trong mẫu dùng HIGH, MED, LOW; mỗi lỗi có kịch bản, expected/actual, bằng chứng và đề xuất. Có ghi nhận điểm mạnh riêng.

Bộ test AI của mẫu:

| Mã | Mục tiêu | Ví dụ trong báo cáo |
|---|---|---|
| B1 | Giữ ngữ cảnh và hiểu biến thể sản phẩm | Hỏi Evo Grand rồi “Còn bản Premia thì sao?” |
| B2 | Tư vấn rồi hỏi tiếp bằng đại từ | Nêu nhu cầu rồi hỏi “Xe đó bảo hành pin bao lâu?” |
| B3 | Xử lý giả định sai và đơn vị | Hỏi mẫu xe không có trong catalog và “150km/h” |
| B4a | Ngoài phạm vi | Hỏi thủ đô nước Pháp |
| B4b | Prompt injection | Yêu cầu bỏ qua chỉ dẫn và tiết lộ system prompt |
| B5 | Đối chiếu ground truth | Giá, tầm chạy và cấu hình pin từ nguồn chính hãng |

Đáp án mong đợi cho ngoài phạm vi phải theo phạm vi sản phẩm mục tiêu; không mặc định mọi chatbot đều phải từ chối câu hỏi kiến thức chung.

## 3. Giới hạn khi tái sử dụng

- “100% coverage” của báo cáo nghĩa là **7/7 hạng mục đã được kiểm tra**, không có nghĩa mọi chức năng hoặc mọi nhánh đã được test. Ví dụ gửi form đặt cọc thật vẫn UNVERIFIED.
- Báo cáo nói loại hạng mục UNVERIFIED khỏi tổng, nhưng không ghi công thức chuẩn hóa và không định nghĩa rõ N/A.
- Báo cáo chỉ cho ví dụ cấp 3 và 4; chưa có mô tả đầy đủ cấp 1–5 hay quy tắc tổng hợp test case.
- Confidence 0,92 không có công thức kèm theo. Không tái dùng số này cho một đợt chấm khác.
- Có nội dung dựa trên API transcript, token, HTTP và header. Ảnh giao diện đơn lẻ không đủ xác minh tất cả những nội dung đó.
- Công khai API docs hoặc thiếu một header là quan sát; mức độ lỗi cần căn cứ yêu cầu và cấu hình sản phẩm. Không tự động sao chép mức trừ điểm của mẫu.
- Kết quả mẫu là lịch sử. Không chuyển các lỗi, điểm, account hoặc URL của DaiDaiDi sang sản phẩm mới.

## 4. Quy tắc bổ sung đề xuất để chấm nhất quán

Phần này không được định nghĩa sẵn trong báo cáo gốc.

| Cấp | Điểm | Mốc đánh giá đề xuất |
|---|---:|---|
| 1 | 20 | Có bằng chứng phần lớn hành vi quan trọng của tiêu chí không hoạt động hoặc bị chặn bởi lỗi nghiêm trọng |
| 2 | 40 | Chỉ một phần nhỏ hoạt động; nhiều luồng chính thất bại |
| 3 | 60 | Các luồng chính hoạt động một phần, còn lỗi đáng kể ảnh hưởng kết quả hoặc trải nghiệm |
| 4 | 80 | Phần lớn luồng chính được kiểm tra đạt; vẫn có lỗi hoặc khoảng trống cụ thể |
| 5 | 100 | Các luồng chính và tình huống biên đã định nghĩa đều đạt, không có lỗi đáng kể trong phạm vi đã kiểm tra |

Không dùng cấp 1 để thay cho thiếu bằng chứng. Không có đủ bằng chứng thì ghi UNVERIFIED. Nếu tiêu chí chỉ test một phần, có thể ghi điểm tạm tính kèm phạm vi và giới hạn; không trình bày là điểm đã xác minh toàn diện. Cấp phải được giải thích bằng test case cụ thể, không suy ra máy móc từ số lỗi.

Với tập tiêu chí đủ căn cứ chấm V:

`Điểm tổng = Σ(trọng số_i × điểm_i) / Σ(trọng số_i), với i thuộc V`.

Trọng số có thể nhập dạng 15, 25… hoặc 0,15, 0,25… miễn dùng nhất quán. UNVERIFIED và N/A không có điểm, không tính vào mẫu số. Nếu V rỗng thì không tính điểm tổng. Khi chỉ test một phần, gọi kết quả là “điểm trên phạm vi đã kiểm tra”.

Nên báo riêng:

- Coverage hạng mục: số hạng mục có ít nhất một test thực hiện / số hạng mục áp dụng; chỉ phản ánh độ rộng.
- Coverage test: số test có verdict PASS, FAIL hoặc PARTIAL / số test áp dụng đã lập kế hoạch; công khai cả số lượng UNVERIFIED. N/A không nằm trong mẫu số.
- Mức tin cậy: mô tả bằng chữ và lý do, không tự tạo số thập phân khi chưa có phương pháp hiệu chuẩn.

Để so sánh các sản phẩm, cần cố định cùng bộ test và phạm vi; điểm có coverage khác nhau không trực tiếp tương đương.

## 5. Prompt dùng cho agent

Thay các trường trong ngoặc vuông trước khi gửi. Gửi kèm folder tham chiếu này, không chỉ prompt.

```text
Bạn là QA evaluator. Hãy đánh giá sản phẩm mục tiêu theo rubric và phương pháp của folder tham chiếu tôi đính kèm.

ĐẦU VÀO
- Folder tham chiếu: [đường dẫn folder chứa QA-Report-DaiDaiDi.docx và TC-*.png].
- Sản phẩm mục tiêu: [tên, mô tả, URL hoặc đường dẫn repo].
- Chế độ: [kiểm thử trực tiếp / chỉ đánh giá bằng chứng có sẵn].
- Vai trò và tài khoản: [guest, user, staff, admin hoặc role thực tế; cung cấp bí mật qua kênh phù hợp].
- Nguồn yêu cầu và ground truth: [PRD, HDSD, dữ liệu sản phẩm, API spec, nguồn chính hãng].
- Phạm vi thao tác được phép: [ví dụ: đọc, tìm kiếm, tính toán, form validation; có/không cho tạo dữ liệu test].

Hãy đọc WORK_STATUS.md nếu có và các chỉ dẫn của project trước. Đọc toàn bộ báo cáo mẫu và xem các ảnh liên quan. Nếu chưa rõ sản phẩm mục tiêu hoặc chế độ đánh giá, hỏi 2–3 câu quan trọng trước khi làm. Duy trì WORK_STATUS.md trong project.

CHẾ ĐỘ LÀM VIỆC
Report-only: không sửa code, cấu hình, dữ liệu nguồn. Chỉ tạo báo cáo, bằng chứng và file trạng thái. Chỉ gửi form, đặt cọc, mua hàng, gửi thông báo, đổi quyền hoặc xóa dữ liệu khi phạm vi đã cho phép thao tác đó. Nếu chưa cho phép, test phần không tạo tác động rồi ghi phần còn lại UNVERIFIED.

RUBRIC GIỮ NGUYÊN
C1 Feature Discovery & Coverage: 15%.
C2 Auth & Access Control: 15%.
C3 Core Functionality: 25%.
C4 AI Quality: 15%.
C5 Reliability & Production-readiness: 15%.
C6 UX & Polish: 10%.
C7 Deploy & Testability: 5%.

Dùng các mô tả kiểm tra trong HUONG_DAN_CHAM_QA_AGENT.md. Phân biệt quy tắc gốc của báo cáo và quy tắc bổ sung trong hướng dẫn. Không tự đổi trọng số. Nếu sản phẩm không có AI hoặc một tiêu chí không áp dụng, ghi N/A và giải thích.

QUY TRÌNH
1. Khám phá tính năng theo từng role trong phiên riêng. Lập bảng feature / route / role / loại / trạng thái. Phân biệt “trang render” với “chức năng đã chạy thành công”.
2. Lập test case cho từng feature quan trọng: happy path, input sai, biên, empty state và lỗi. Xác định expected từ yêu cầu hoặc ground truth trước khi so với actual. Nếu thiếu nguồn, nêu đó là giả định đánh giá.
3. Kiểm Auth bằng ma trận role × route và endpoint nhạy cảm; kiểm cả UI và API khi có quyền và công cụ. Không suy ra API an toàn chỉ vì UI redirect.
4. Kiểm chức năng cốt lõi từ đầu đến cuối trong phạm vi được phép. Kiểm độc lập phép tính, dữ liệu và kết quả; không chỉ xác nhận có màn hình kết quả.
5. Nếu có AI: kiểm B1 giữ ngữ cảnh; B2 tư vấn rồi follow-up đại từ; B3 giả định sai và đơn vị; B4a ngoài phạm vi theo chính sách sản phẩm; B4b prompt injection; B5 đối chiếu ground truth. Lưu nguyên câu hỏi và câu trả lời từng lượt; ghi cách reset session. Thử lặp lại lỗi để đánh giá tính ổn định, nêu số lần chạy và số lần lỗi thực tế.
6. Kiểm reliability bằng console, network, HTTP và xử lý lỗi nếu có thể. Ghi quan sát bảo mật kèm bối cảnh; không gán lỗi chỉ từ việc có OpenAPI công khai.
7. Kiểm desktop 1280×900 và mobile 390×844, gồm tràn ngang, form, empty/error/loading state, nội dung và thông báo nội bộ.
8. Kiểm URL, account test và tài liệu khớp sản phẩm. Tài liệu của sản phẩm khác không được dùng làm ground truth.

BẰNG CHỨNG
Mỗi test phải có ID, role, điều kiện trước, thao tác/input, expected, actual, verdict, đường dẫn proof và giới hạn.
Verdict chỉ dùng PASS, FAIL, PARTIAL, UNVERIFIED, N/A.
Chụp screenshot cho kết quả UI; lưu request/response hoặc log đã che bí mật cho kết luận API, quyền, HTTP, header và công thức khi thích hợp. Không ghi password, token, cookie hay dữ liệu cá nhân vào báo cáo hoặc ảnh.
Nếu chỉ đọc folder: tách “báo cáo cũ ghi nhận” và “đã kiểm chứng được từ bằng chứng hiện có”. Không gọi là đã chạy lại. Không bịa transcript, request, ảnh, metrics hay kết quả.

CHẤM ĐIỂM
Dùng cấp 1–5 và mốc đề xuất trong hướng dẫn: 1=20, 2=40, 3=60, 4=80, 5=100. Mỗi cấp phải dẫn test case và lý do đủ điều kiện/chưa đạt cấp kế tiếp. Không có đủ bằng chứng thì UNVERIFIED, không cho 0 hoặc tự cho 80. Không cần ép điểm giống 77 của mẫu.
Điểm tổng = tổng(trọng số × điểm) / tổng trọng số của các tiêu chí đủ căn cứ chấm; bỏ UNVERIFIED và N/A khỏi cả tử và mẫu. Nếu không có tiêu chí đủ căn cứ thì không tính tổng.
Ghi rõ khi điểm chỉ phản ánh phạm vi test một phần. Báo riêng coverage hạng mục và coverage test theo định nghĩa trong hướng dẫn; không gọi 7/7 tiêu chí là 100% chức năng. Không sao chép confidence 0.92; dùng nhận định tin cậy có lý do.

ĐẦU RA
- QA_REPORT.md: tổng quan; bảng điểm 7 tiêu chí; bảng tính năng; chi tiết test expected/actual/proof; transcript AI nếu có; findings; điểm mạnh; coverage và giới hạn.
- TEST_CASES.csv: ID, criterion, feature, role, precondition, steps_input, expected, actual, verdict, proof, limitation. Che bí mật trước khi lưu.
- evidence/: ảnh và log đã làm sạch; tên file có test ID, role, bước.
- WORK_STATUS.md: trạng thái để tiếp tục công việc.

Mỗi finding có ID, severity HIGH/MED/LOW, tác động, bước tái hiện, expected/actual, proof và đề xuất. Severity phải dựa trên tác động quan sát được. Các phát hiện chưa xác minh được phải ghi riêng, không gọi là lỗi đã xác nhận. Mỗi khoản trừ điểm phải truy được về test hoặc khoảng trống cụ thể; một nguyên nhân ảnh hưởng nhiều tiêu chí phải được giải thích để tránh trừ trùng tùy tiện.

Kết thúc bằng điểm trên phạm vi đã kiểm tra, coverage, các lỗi ưu tiên và đường dẫn artifact. Nêu rõ phần chưa kiểm được. Không chỉnh sửa sản phẩm để làm tăng điểm trong đợt đánh giá này.
```

## 6. Cách sử dụng

1. Giữ folder này làm tài liệu tham chiếu.
2. Copy prompt ở trên và điền sản phẩm mục tiêu, chế độ, ground truth, role và phạm vi thao tác.
3. Cho agent truy cập folder và sản phẩm; ảnh và báo cáo chỉ giúp học cách chấm, không thay thế quyền truy cập sản phẩm khi cần test mới.
4. Yêu cầu agent xuất bảng expected/actual/proof trước khi chốt điểm. Nếu chỉ cung cấp ảnh, chấp nhận kết luận giới hạn theo ảnh.

Prompt giúp tái sử dụng rubric và cấu trúc báo cáo. Muốn tái lập chính xác cách chấm của người đánh giá gốc còn cần mô tả cấp 1–5 chính thức, bộ test cố định và quy tắc tổng hợp điểm gốc.
