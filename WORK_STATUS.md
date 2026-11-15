# Trạng thái mới nhất — biến thể câu hỏi FAQ (2026-10-14)

- **Mục tiêu hiện tại:** kiểm tra toàn bộ FAQ gốc và các cách diễn đạt đồng nghĩa qua endpoint chat web.
- **Việc đã hoàn thành:** chạy 41 câu FAQ gốc và 45 biến thể đồng nghĩa hợp lệ qua `POST /api/v1/chat`: 86/86 thành công. Answer khớp nội dung FAQ đã lưu, có source; exact đi `match_type=exact`, đồng nghĩa đi `match_type=synonym`, mọi lượt đều `faq_hit`, Jev=false, Writer=false. Lượt đầu có 8 lỗi: hai alias “làm sao/ra sao cho an toàn” bị chuẩn hóa sai và 6 input generator tạo lặp từ vô nghĩa; đã thêm alias toàn cụm và loại case sinh sai. Log cũng cho thấy fallback bị 500 vì adapter truyền kwarg `curated_faq` không có trong `ChatLab.__init__`; đã bỏ kwarg không hỗ trợ. Rebuild backend và lượt chạy lại đạt 86/86. Một case typo riêng đã xác nhận ở lượt trước.
- **Việc đang làm:** không còn ca lỗi trong bộ exact/synonym đã chạy.
- **File đã sửa/tạo:** `chat_cli_lab/curated_faq.py`; `src/services/chat_cli_adapter.py`; `WORK_STATUS.md`. `faq_content.json`, `data_v4`, frontend và CLI core không đổi.
- **Quyết định quan trọng:** biến thể được sinh từ từng phrase alias áp dụng trực tiếp cho mỗi câu hỏi, loại các thay thế lồng cụm tạo lặp từ; exact/alias giữ answer/source đã lưu. Fallback sau FAQ miss dùng constructor ChatLab đúng với chữ ký hiện tại.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy full unit/acceptance suite. Các case gửi qua API backend mà frontend sử dụng, không bấm nút trong browser.
- **Bước tiếp theo:** người dùng có thể thử trực tiếp các câu tự nhiên khác tại `/advisor`; nếu có cách hỏi thường dùng bị miss, bổ sung alias đúng phạm vi.

---

# Trạng thái trước — làm lại và kiểm tra FAQ qua chat web (2026-10-14)

- **Mục tiêu hiện tại:** giữ FAQ dùng chung có căn cứ từ Data v4 và xác nhận chat web trả lại đáp án đã ghi.
- **Việc đã hoàn thành:** thay bộ 9 dòng cũ bằng 2 FAQ schema 3 `grounded`: `Sạc pin tại nhà thế nào cho an toàn?` và `Mốc bảo dưỡng xe máy điện lần đầu và các lần sau là khi nào?`. Hỏi mỗi câu lần đầu qua `POST /api/v1/chat`; runtime trả lời có 1 và 2 citations, lưu đúng nội dung đã trả. Hỏi lại từng câu qua cùng endpoint: cả hai route=`faq_hit`, `jev_intent_called=false`, `writer_called=false`; nội dung response khớp câu trả lời trong JSON sau khi bỏ citation markers. Hit count hiện là 2 cho cả hai.
- **Việc đang làm:** không còn bước dữ liệu/API đang chạy; chờ người dùng xem FAQ trên trang advisor.
- **File đã sửa/tạo:** `chat_cli_lab/state/faq.json` (được runtime ghi lại; 2 FAQ); `chat_cli_lab/state/faq_view.md` (view do store tạo); `WORK_STATUS.md`.
- **Quyết định quan trọng:** bỏ câu giá/danh sách xe và các FAQ cũ/trùng vì câu xe cụ thể do catalog xử lý, các FAQ cũ có fingerprint lỗi thời hoặc nội dung chồng lấn. Giữ 2 câu đã trả lời và lưu thành FAQ `grounded`. Data v4 chỉ đọc. Frontend `backend-chat-service.ts` gọi endpoint `/chat` trên cùng API base `/api/v1`; đã xác nhận trang `/advisor` HTTP 200 và test API đó.
- **Lỗi/vấn đề còn tồn tại:** không thao tác được nút gửi/đọc DOM trực tiếp trên browser vì cả CUA và Node REPL automation đều lỗi khởi tạo kernel (`failed to write kernel assets`). Một câu hỏi cảnh báo thiết bị nóng bị Jev hỏi làm rõ; câu checklist bảo dưỡng trả `related_only`; cả hai không được lưu vào FAQ. Vì vậy đã bỏ khỏi bộ cuối.
- **Bước tiếp theo:** mở `/advisor` và hỏi đúng hai câu FAQ ở trên nếu cần xác nhận phần render trong giao diện browser.

---

# Kết quả trước — kiểm tra một số câu FAQ qua API chat (2026-10-14)

- **Mục tiêu hiện tại:** kiểm tra bằng API live xem một số câu trong FAQ trả lời được không và xác nhận đường chạy FAQ.
- **Việc đã hoàn thành:** build backend mới và xác nhận `/api/v1/status` báo `engine=chat_cli_lab`, `mode=live`. Gửi 4 câu FAQ đã có trong `chat_cli_lab/state/faq.json` qua `POST /api/v1/chat`: câu hỏi giá Amio S2 và an toàn sạc trong nhà được trả lời có citation; câu hỏi lưu ý sạc tại nhà và hạng mục bảo dưỡng định kỳ trả về “Dữ liệu hiện có chưa đủ”. Cả 4 trace có `jev_intent_called=true`; 2 câu được trả lời có `writer_called=true`; không câu nào đi từ FAQ cache trong lượt kiểm tra này.
- **Việc đang làm:** bàn giao kết quả để người dùng kiểm tra luồng FAQ/cache.
- **File đã sửa/tạo:** `WORK_STATUS.md`.
- **Quyết định quan trọng:** gửi câu hỏi qua đúng endpoint backend mà frontend gọi; mỗi câu là request độc lập. Không sửa logic FAQ trong lượt kiểm tra này.
- **Lỗi/vấn đề còn tồn tại:** phần FAQ chưa được xác nhận là câu trả lời cache: dù câu hỏi trùng FAQ, trace hiện thấy Jev và writer được gọi ở 2 câu trả lời thành công. Không kiểm tra giao diện hiển thị trong browser.
- **Bước tiếp theo:** rà soát vì sao các FAQ exact chưa được chọn/được xác minh bởi runtime `chat_cli_lab`, rồi chạy lại các câu sau khi có yêu cầu sửa.

# Trạng thái mới nhất — nối chat frontend sang `chat_cli_lab` (2026-10-14)

- **Mục tiêu hiện tại:** dùng runtime ChatLab hiện có trả lời cho trang chat qua API `/api/v1/chat`, thay đường Agent V2/RAG ở endpoint chat.
- **Việc đã hoàn thành:** thêm adapter gọi trực tiếp `ChatLab.answer()` ở chế độ live; chuyển nguyên văn đáp án và citations sang `ChatResponse`; lưu/khôi phục state phiên CLI trong `Conversation.state_json` để hội thoại nối tiếp; cập nhật `/status` báo engine `chat_cli_lab`; mount thư mục `chat_cli_lab/state` để FAQ JSON còn bền qua lần dựng lại container. Endpoint, request/response DTO và frontend transport giữ nguyên.
- **Việc đang làm:** rà soát thay đổi và merge đang mở trước khi bàn giao.
- **File đã sửa/tạo:** `src/services/chat_cli_adapter.py` (mới), `src/api/routes.py`, `docker-compose.yml`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** gọi module Python trực tiếp, không chạy subprocess; giữ API `/chat`; dùng `chat_cli_lab/state/faq.json` và Data v4 hiện tại. Backend cần `TYPESAFE_API_KEY` và `OPENAI_API_KEY` từ environment Compose.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy test hay kiểm tra API live theo lựa chọn của người dùng; merge `origin/HaTrungDung` vẫn chưa commit.
- **Bước tiếp theo:** người dùng rà soát diff; sau đó tự rebuild backend và thử chat trên frontend. Nếu muốn mình chạy kiểm tra tích hợp, cần người dùng yêu cầu riêng.

---# Trạng thái mới nhất — giải phóng cổng frontend (2026-10-14)

- **Mục tiêu hiện tại:** giúp frontend khởi động sau lỗi `EADDRINUSE` tại cổng 3000.
- **Việc đã hoàn thành:** dừng đúng tiến trình Next.js do phiên hỗ trợ khởi chạy; kiểm tra cổng 3000 hiện không còn tiến trình LISTEN. Theo log người dùng gửi, backend đã sẵn sàng.
- **Việc đang làm:** chờ người dùng khởi động lại frontend/launcher trong terminal của họ.
- **File đã sửa/tạo:** chỉ cập nhật `WORK_STATUS.md`.
- **Quyết định quan trọng:** không dừng tiến trình nào khác; backend và PostgreSQL được giữ nguyên.
- **Lỗi/vấn đề còn tồn tại:** chưa xác minh lại giao diện sau khi người dùng chạy lại.
- **Bước tiếp theo:** chạy lại `run.ps1` từ thư mục gốc repo hoặc chỉ chạy frontend nếu backend hiện tại vẫn sẵn sàng.

---# Trạng thái mới nhất — khởi động backend và frontend (2026-10-14)

- **Mục tiêu hiện tại:** chạy toàn ứng dụng P-148 và giữ nguyên route/API Agent V2.
- **Việc đã hoàn thành:** khôi phục Agent V2 cùng dependency `src/services` và `src/rag` từ commit trước lần xóa `ac45126`; build lại image backend. Chạy root `run.ps1`: backend health trả `ok` trên `http://localhost:8001`; Next.js báo Ready tại `http://localhost:3000`; frontend nhận `NEXT_PUBLIC_API_BASE_URL` từ launcher. Không chạy test suite.
- **Việc đang làm:** ứng dụng đang chạy trong phiên launcher; merge `origin/HaTrungDung` vẫn chưa commit.
- **File đã sửa/tạo:** khôi phục 56 file dưới `src/agent/**`, `src/rag/**`, `src/services/**`; cập nhật `WORK_STATUS.md`.
- **Quyết định quan trọng:** giữ nguyên API `/chat` và DTO hiện có; không sửa `chat_cli_lab`; package khôi phục được stage trong merge hiện hành cùng thay đổi đã nhập từ HaTrungDung.
- **Lỗi/vấn đề còn tồn tại:** Next.js cảnh báo có nhiều lockfile và chọn root `P-148`; cảnh báo không ngăn dev server sẵn sàng. Chưa kiểm tra luồng UI/chat thủ công.
- **Bước tiếp theo:** người dùng mở lại `http://localhost:3000` để xem UI; rà soát merge diff rồi chạy `git commit -m "Merge HaTrungDung into NguyenMinhHien"` khi sẵn sàng.

# Trạng thái mới nhất — khôi phục Agent V2 để backend khởi động (2026-10-14)

- **Mục tiêu hiện tại:** khởi động backend cho frontend dùng, giữ nguyên `POST /chat`, `ChatRequest`/`ChatResponse` và boundary Agent V2.
- **Việc đã hoàn thành:** người dùng cho phép triển khai theo contract. Xác nhận Docker log lỗi vì `src.agent.orchestrator` bị thiếu; PostgreSQL healthy. Tìm được Agent V2 đầy đủ trong Git ngay trước commit `ac45126` đã xóa package. Khôi phục riêng 39 file `src/agent/**` từ `ac45126^` và stage chúng trong merge đang mở; không thay `chat_cli_lab` hay frontend. Không còn unresolved merge conflicts.
- **Việc đang làm:** rà soát import/data boundary và build lại backend container để xác nhận Uvicorn khởi động.
- **File đã sửa/tạo:** khôi phục 39 file trong `src/agent/**`; cập nhật `WORK_STATUS.md`.
- **Quyết định quan trọng:** dùng implementation Agent V2 trong lịch sử Git làm nguồn gốc cho contract đang được route/tài liệu yêu cầu; không tạo fallback stub, không đổi route/API, không nối hoặc sửa CLI.
- **Lỗi/vấn đề còn tồn tại:** backend container cũ đang restart cho tới khi image được build lại.
- **Bước tiếp theo:** build backend image, kiểm tra trạng thái health/log; sau đó cập nhật trạng thái merge và báo lệnh hoàn tất nếu container sẵn sàng.

# Trạng thái mới nhất — backend không khởi động khi chạy toàn ứng dụng (2026-10-14)

- **Mục tiêu hiện tại:** xác định vì sao `run.ps1` không khởi động được backend để frontend gọi API.
- **Việc đã hoàn thành:** đọc Docker Compose logs: backend restart do `ModuleNotFoundError: No module named 'src.agent'` khi `src/api/routes.py` import `src.agent.orchestrator`. PostgreSQL healthy. Kiểm tra source hiện tại: không có module `src/agent/orchestrator.py`; `src/api/endpoints/chat.py` chỉ là TODO. `origin/HaTrungDung` cũng không có `src/agent` hoặc `src/agents` tracked files. Merge vẫn đang ở trạng thái chưa commit, không có conflict chưa xử lý và merge diff không thay đổi `chat_cli_lab`.
- **Việc đang làm:** chưa sửa backend hoặc thay API/kiến trúc; chờ xác nhận phạm vi sửa missing orchestrator.
- **File đã sửa/tạo:** chỉ cập nhật `WORK_STATUS.md` theo hướng dẫn trạng thái.
- **Quyết định quan trọng:** lỗi không nằm ở `NEXT_PUBLIC_API_BASE_URL` hay PostgreSQL; cần implementation tương thích cho `src.agent.orchestrator.respond` để backend khởi động. Không tự tạo stub/fallback vì sẽ thay hành vi chat và contract.
- **Lỗi/vấn đề còn tồn tại:** backend không thể khởi động cho tới khi có module `src.agent.orchestrator`; frontend đang có thể mở nhưng các API backend không sẵn sàng.
- **Bước tiếp theo:** xác nhận có thể triển khai adapter/orchestrator theo tài liệu Agent V2 hiện có, rồi build lại backend image và chạy kiểm tra theo yêu cầu.

# Trạng thái mới nhất — chẩn đoán merge origin/HaTrungDung bị abort (2026-10-14)

- **Mục tiêu hiện tại:** giải thích lý do `git merge remotes/origin/HaTrungDung` thất bại.
- **Việc đã hoàn thành:** xác nhận branch hiện tại là `NguyenMinhHien`; fetch đã lấy remote refs; merge abort vì năm file frontend đang có chỉnh sửa local trùng với file merge muốn thay: `frontend/WORK_STATUS.md`, `frontend/planning/backlog.md`, `frontend/planning/sprints/sprint-02.md`, `frontend/src/app/globals.css`, `frontend/src/features/home/UserHomeView.tsx`. `MERGE_HEAD` không tồn tại, nên không có merge dang dở.
- **Việc đang làm:** không có thao tác Git tiếp theo; chờ người dùng quyết định cách giữ/chốt thay đổi local trước khi merge lại.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` để ghi trạng thái chẩn đoán.
- **Quyết định quan trọng:** không stash, reset, commit, hoặc chạy merge/fetch thay người dùng; cảnh báo LF/CRLF là warning riêng, không phải nguyên nhân abort.
- **Lỗi/vấn đề còn tồn tại:** working tree có nhiều thay đổi local khác; merge tiếp có thể phát hiện thêm đường dẫn bị chặn/conflict sau khi năm file đầu được xử lý.
- **Bước tiếp theo:** người dùng xem diff và quyết định commit các thay đổi có chủ đích trước khi merge; chỉ stage file đã rà soát, không `git add .` mù quáng.

---
# Trạng thái mới nhất — rà soát nối FAQ vào frontend (2026-10-14)

- **Mục tiêu hiện tại:** đưa FAQ runtime của `chat_cli_lab` vào luồng frontend/backend nhưng giữ nguyên logic cốt lõi và kiến trúc đã có.
- **Việc đã hoàn thành:** xác nhận `frontend/src/services/backend-chat-service.ts` đang gọi `POST /api/v1/chat`; `src/api/routes.py` chuyển sang `src.agent.orchestrator.respond`, nhưng `src/agent/orchestrator.py` không có trong checkout. FAQ/ChatLab nằm trong `chat_cli_lab`; trang `jev_faq_lab.html` gọi server local-only của lab. Đã hỏi giao diện đích (frontend chính hay chat lab), chưa nhận lựa chọn.
- **Việc đang làm:** chưa sửa code tích hợp; làm rõ boundary/runtime để không thay logic hoặc tự đổi kiến trúc.
- **File đã sửa/tạo:** chỉ cập nhật `WORK_STATUS.md` cho lần rà soát này.
- **Quyết định quan trọng:** không nối frontend chính sang process/server lab hoặc thay runtime `/api/v1/chat` khi chưa chốt adapter và mục tiêu UI; đây sẽ là đổi đường chạy, trái yêu cầu giữ kiến trúc nếu tự quyết.
- **Lỗi/vấn đề còn tồn tại:** chưa có backend chat implementation source trong checkout ở đường import hiện tại; API contract frontend gọi không thể được xác nhận đang thực thi ChatLab logic.
- **Bước tiếp theo:** người dùng xác nhận tích hợp vào frontend chính hay tiếp tục dùng trang chat lab; nếu là frontend chính, cần chốt adapter trong backend hiện hữu mà không sửa ChatLab core.

---
# Trạng thái mới nhất — chẩn đoán PowerShell không nhận lệnh git (2026-10-14)

- **Mục tiêu hiện tại:** tìm nguyên nhân `git fetch --all` báo `git` không xác định.
- **Việc đã hoàn thành:** PowerShell của Codex tìm Git bundled ở `.cache/codex-runtimes/.../native/git/cmd`; Git máy đã cài tại `C:\Program Files\Git\cmd\git.exe` (version 2.50.1). Persistent User PATH và Machine PATH không có đường dẫn Git, nên terminal PowerShell người dùng không resolve được tên `git`. Chưa chạy fetch.
- **Việc đang làm:** không còn; hướng dẫn người dùng thêm Git vào PATH phiên hiện tại hoặc PATH người dùng.
- **File đã sửa/tạo:** `WORK_STATUS.md` בלבד.
- **Quyết định quan trọng:** không chạy `git fetch --all` thay người dùng; chỉ cung cấp lệnh sửa PATH và lệnh để họ tự chạy fetch.
- **Lỗi/vấn đề còn tồn tại:** PATH của cửa sổ PowerShell người dùng chưa được cập nhật.
- **Bước tiếp theo:** người dùng chạy `$env:Path += ';C:\Program Files\Git\cmd'`, kiểm tra `git --version`, rồi chạy `git fetch --all`.

---
# Trạng thái mới nhất — hiển thị đường FAQ/API trong CLI (2026-10-14)

- **Mục tiêu hiện tại:** giúp người dùng nhìn được một câu trả lời đến từ FAQ cache hay từ các nhánh API/code, phục vụ theo dõi chi phí.
- **Việc đã hoàn thành:** cập nhật `main.py` để `--trace` in summary dễ đọc: FAQ hit/miss, Jev intent API, Jev answer riêng, lượt AI chọn nguồn, Writer/verifier, usage/cost do provider báo và trạng thái lưu FAQ khi có. Đối chiếu trace user gửi: FAQ miss; Jev intent API, Writer và verifier đã gọi; Jev answer riêng không gọi; câu chọn giá được recovery bằng code.
- **Việc đang làm:** không còn phần authoring trong scope. Chưa chạy CLI/test; người dùng sẽ tự kiểm tra bằng lệnh hiện có.
- **File đã sửa/tạo:** `chat_cli_lab/main.py`, `chat_cli_lab/description/17_cleanup_and_docs.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** phân biệt Jev intent API với Jev trả lời riêng; FAQ cache hit không đồng nghĩa chắc chắn không gọi Jev nếu đường đi kiểm intent trước. Chỉ hiện cost/token do provider trả, không tự ước tính tổng chi phí.
- **Lỗi/vấn đề còn tồn tại:** trường `Data faq` trong output cũ cho biết lượt đó đã ghi FAQ theo `main.py`; chi phí writer/verifier chưa hiện nếu provider không trả cost. Chưa xác nhận trực tiếp output CLI sau sửa theo yêu cầu người dùng tự check.
- **Bước tiếp theo:** người dùng chạy lại `run.ps1 -Mode live --trace`, nhập lại câu hỏi và xem khối `Kiểm tra FAQ/API`.

---

# CV Vinmec cho nguyện vọng 1 FDE và nguyện vọng 2 Product Manager (2026-10-14, hoàn tất bản theo bằng chứng hiện có)

- **Mục tiêu hiện tại:** đánh giá CV theo tiêu chí track người dùng gửi; viết lại bản tiếng Anh theo Forward Deployed Engineer cho Vinmec Hà Nội, đồng thời thể hiện năng lực phù hợp Product Manager.
- **Việc đã hoàn thành:** đọc trạng thái/CV/builder và bằng chứng hiện tại; người dùng xác nhận PM là Product Manager. Viết CV tiếng Anh ưu tiên FDE: Xe X đứng đầu, mô tả prototype, bộ đánh giá 100 tình huống, phân tích lỗi và báo cáo; kế tiếp Commuin Social/RAG; thu gọn hai ví dụ ML. Title/profile/skills chuyển sang FDE, chỉ ghi mục tiêu hợp tác với nhóm lâm sàng. Đã xuất Word/PDF, render và xem toàn trang sạch; 19 kiểm nội dung đạt, bộ benchmark có đúng 100 case, 8 hyperlink khớp, không CLI/track changes. Một trang A4, text bounds x18.0-572.52pt y40.04-763.93pt; DOCX 142781 bytes, PDF 118137 bytes.
- **Việc đang làm:** không còn phần authoring/QA bắt buộc với thông tin đã có. Hai câu hỏi về stakeholder/dẫn nhóm và sẵn sàng làm việc bệnh viện còn chờ trả lời; các claim tương ứng đang được bỏ khỏi CV.
- **File đã sửa/tạo:** WORK_STATUS.md; artifact riêng C:/Users/DELL/.codex/visualizations/2026/10/12/01a12f13-447e-7cf3-94e4-97d1651417a7/cv_ai20k/vinmec_fde/: artifact.md, build_fde_cv.py, export_word.ps1, portrait.jpg, qa/evidence_notes.md, qa/verify_cv.py, qa/verification.json, qa/pdf_text.txt, qa/cv_content.txt, qa/cv-1.png; output/Nguyen_Minh_Hien_Vinmec_FDE_CV.docx và .pdf. Giữ bản DS/ML cũ.
- **Quyết định quan trọng:** giữ giao diện cũ/tiếng Anh, không nhắc CLI theo yêu cầu trước; không tự thêm chức danh lead/PM hay kinh nghiệm bệnh viện. Không đưa tỷ lệ trúng tuyển khi thiếu chỉ tiêu, đối thủ và điểm phỏng vấn. Không dùng JD tuyển AI/ML toàn thời gian trước đó để thay rubric track người dùng mới gửi.
- **Lỗi/vấn đề còn tồn tại:** chưa có ví dụ do người dùng cung cấp về giao tiếp bác sĩ, discovery hay leadership; điều này là thiếu minh chứng, không kết luận người dùng thiếu năng lực. Dùng Word/Poppler vì LibreOffice không có. Chưa xác minh lại URL công khai. Thông báo dùng 12 AM 14/10 nên không tự coi form còn mở. Không gửi form/hồ sơ.
- **Bước tiếp theo cần làm:** bàn giao CV cùng đánh giá theo rubric; nếu người dùng trả lời các câu hỏi còn lại, cập nhật riêng các claim được xác nhận và xuất/render lại. Ưu tiên chuẩn bị một case khám phá workflow/MVP/tiêu chí thành công cho phỏng vấn, không tự ghi case giả vào CV.

# Trạng thái mới nhất — bỏ FAQ thông tin xe đã xử lý bằng code (2026-10-14)

- **Mục tiêu hiện tại:** gỡ khỏi FAQ cache các câu hỏi thông tin mẫu xe rõ ràng mà leader yêu cầu trả lời bằng code.
- **Việc đã hoàn thành:** rà 136 FAQ theo source fields; xóa 132 câu về giá, thông số, tầm chạy, sạc, bảo hành, tính năng và so sánh mẫu xe. Giữ 4 câu hướng dẫn chung dựa trên tài liệu. Cả 4 câu còn lại đã replay chứng cứ đạt; JSON và `faq_view.md` đồng bộ.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/state/faq.json`, `chat_cli_lab/state/faq_view.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** FAQ cache chỉ giữ hướng dẫn chung có nguồn tài liệu; thông tin mẫu xe có cấu trúc và phép so sánh được gỡ để CLI xử lý bằng code.
- **Lỗi/vấn đề còn tồn tại:** không còn FAQ thông tin mẫu xe trong cache; câu hỏi chưa có chứng cứ vẫn cần bổ sung nguồn trước khi thêm.
- **Bước tiếp theo:** leader/code xử lý truy vấn mẫu xe trực tiếp từ Data v4.

---# FAQ khách hàng đặt trong chat_cli_lab — đã được thay thế (2026-10-14)

Bộ FAQ runtime hiện được quản lý trong `chat_cli_lab/state/faq.json`; xem trạng thái mới nhất ở đầu file. Tài liệu Markdown 23 câu của lần trước đã được bỏ sau khi thay bằng FAQ runtime đã rà soát.

---
# Trạng thái mới nhất — 100 câu tư vấn xe và đánh giá live (2026-10-14)

- **Mục tiêu hiện tại:** soạn 100 câu hỏi và đáp án kỳ vọng dựa trên Data v4 cho tư vấn xe theo nhu cầu/ngân sách/quãng đường, pin và chi phí, màu/phiên bản, trả góp, đặt cọc/cửa hàng; hỏi hệ thống live, phân tích lỗi và sửa theo bằng chứng.
- **Việc đã hoàn thành:** đọc trạng thái, hướng dẫn `chat_cli_lab/AGENT.md`, đường `/api/full`, bộ golden cũ và Data v4; xác nhận 19 mẫu active, 5 chính sách. Đã soạn 100 câu và đáp án kỳ vọng (10 nhóm × 10) rồi chạy đủ 100 câu live đầu: 153 planner calls, tổng 921,5 giây; 18 lần Writer bác bản viết lại; nhiều câu bị trả thiếu dữ liệu chung dù có fact. Đã sửa theo nguyên nhân chung: mở thêm nguồn màu/bằng lái/cách lắp pin/chính sách thuê; chọn fact có điều kiện từ Data v4 sau Jev; so giá/km/tải trọng từ số có nguồn; cho trang thử dùng tool tính toán; giữ lời đáp dữ liệu khi Writer bác; nêu giới hạn đặt cọc/cửa hàng. Đã hỏi lại 22 và 8 ca đại diện. Lượt hai hoàn tất 100/100, không có ngoại lệ, tổng 750,12 giây; 44 source_lookup, 20 related_only, 14 tool_answer, 10 needs_official_channel, 7 uncertain, 4 none, 1 clarify; Writer gọi 74, áp dụng 44. Các số route không phải số câu đúng. Đã rà nhiều ca và thấy câu cốp, tính chi phí, câu tổng hợp còn thiếu; đang hỏi lại các ca bị ảnh hưởng bởi sửa sau lúc chạy lượt hai.
- **Việc đang làm:** không còn trong phần đã thực hiện; còn các vấn đề được ghi ở `chat_cli_lab/description/21_consultation_100_live.md` để ưu tiên ở lượt sau.
- **File đã sửa/tạo:** `WORK_STATUS.md`, `chat_cli_lab/benchmark/consultation_100_cases.json`, `benchmark/consultation_100_qa.md`, `benchmark/run_consultation_100_live.py`, các log live/recheck trong `benchmark/`, `spec/21_consultation_100_live.md`, `task/21_consultation_100_live.md`, `description/21_consultation_100_live.md`, `chat_cli_lab/parse.py`, `data_source.py`, `source_answers.py`, `source_context.py`, `natural_writer.py`, `logic.py`, `tool_answers.py`, `jev_faq_lab_server.py`.
- **Quyết định quan trọng:** câu thiếu chứng cứ sẽ có đáp án kỳ vọng nói rõ thiếu; không tự tạo cửa hàng, ưu đãi, lãi suất, quãng đường thực tế hay giá xăng. Chỉ sửa quy tắc chung dựa trên trường/điều kiện và nguồn của Data v4; không tra bảng câu hỏi mẫu để trả lời trong runtime.
- **Lỗi/vấn đề còn tồn tại:** bản cuối sau sửa nhỏ chưa chạy lại đủ 100 ca; đã hỏi lại 14 ca chịu ảnh hưởng, thêm `015,087` và 5 câu mới ngoài benchmark. `015,087` đã trả đúng theo dữ liệu và phép tính chung; các ca `017,020,051,065,089` còn thiếu hoặc trả chưa đúng trọng tâm; dữ liệu chi phí thực tế/ưu đãi/tồn kho/cửa hàng/đặt cọc thiếu. Các thay đổi UI/frontend và backend trước đó đang cùng working tree, phải giữ nguyên. Không có số tiền billed/turn.
- **Bước tiếp theo:** xử lý các lỗi chung còn lại theo mức ưu tiên trong báo cáo; bổ sung dữ liệu/tool được xác minh khi có; chạy lại toàn bộ 100 câu trên cùng một snapshot mã để chấm nghiệm thu cuối.

---

# Trạng thái mới nhất — UX-002 làm mới giao diện frontend (2026-10-14)

- **Mục tiêu hiện tại:** cải thiện tính nhất quán và độ chuyên nghiệp của UI frontend bằng thiết kế theo Tabler, giữ nguyên route, luồng, API và ý nghĩa dữ liệu.
- **Việc đã hoàn thành:** áp dụng token theme kiểu Tabler, tinh chỉnh header/navigation, buttons, forms, panels/cards, chat surfaces, footer và responsive home; sửa placeholder VF 5/7/9 thành thông tin đúng ngữ cảnh; tạo spec/task UX-002 và cập nhật backlog/sprint. Typecheck và production build thành công cho 18 route; xem home desktop/mobile và trang tư vấn trong browser.
- **Việc đang làm:** không còn; bàn giao.
- **File đã sửa/tạo:** `frontend/specs/ui-design-system-refresh.md`, `frontend/tasks/UX-002-visual-refresh.md`, `frontend/planning/backlog.md`, `frontend/planning/sprints/sprint-02.md`, `frontend/WORK_STATUS.md`, `frontend/src/app/globals.css`, `frontend/src/features/home/UserHomeView.tsx`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** giữ route, labels, API, form, permissions và hành vi; dùng token `--tblr-*` trong CSS hiện tại, không thêm dependency hoặc dữ liệu/claims.
- **Lỗi/vấn đề còn tồn tại:** backend catalog không chạy trong phiên xem UI nên homepage hiện trạng thái lỗi tải catalog có sẵn; build thành công nhưng cảnh báo Next chọn workspace root do nhiều lockfile.
- **Bước tiếp theo:** người dùng xem UI và yêu cầu tinh chỉnh trang cụ thể nếu cần.

# Trạng thái mới nhất — dùng intent `out_of_scope` và tra dữ liệu xe (2026-10-14)

- **Mục tiêu hiện tại:** câu hoàn toàn ngoài phạm vi xe dùng intent Jev `out_of_scope` để từ chối; câu còn liên quan xe phải tra Data v4 và trả đáp án có chứng cứ hoặc nói rõ thiếu chứng cứ.
- **Việc đã hoàn thành:** phần 20 trong `spec/task/description` và code đã dùng nhãn `out_of_scope` sẵn có; thêm kiểm tín hiệu xe trước khi từ chối; kiểm feature structured/RAG, chọn fact có nguồn, thu gọn shortlist cho câu hỏi theo xe và tư vấn, bỏ `read_ids` không hợp lệ mà vẫn tiếp tục. Đã kiểm live câu thời tiết (`out_of_scope`), ABS (`no_evidence`), USB (6 fact có nguồn), giá Evo (`source_lookup`) và tư vấn học sinh (`related_only` với 3 gợi ý). Chi tiết và giới hạn ở `chat_cli_lab/description/20_vehicle_domain_source_recovery.md`.
- **Việc đang làm:** bàn giao kết quả phần 20; không chuyển sang phần kế tiếp.
- **File đã sửa/tạo trong phần 20:** `chat_cli_lab/logic.py`, `source_answers.py`, `source_context.py`, `providers.py`, `jev_faq_lab_server.py`, `spec/20_vehicle_domain_source_recovery.md`, `task/20_vehicle_domain_source_recovery.md`, `description/20_vehicle_domain_source_recovery.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** `out_of_scope` mô tả phạm vi câu hỏi, còn `irrelevant` mô tả nguồn AI chọn sai; không dùng `irrelevant` để từ chối câu hỏi về xe. `unknown` không được suy thành `false`; thiếu chứng cứ ABS không đồng nghĩa mọi xe không có ABS. Giữ ổn định ID catalog variant để không làm lệch FAQ cũ.
- **Lỗi/vấn đề còn tồn tại:** tín hiệu xe/alias thuộc tính chưa bao quát mọi cách hỏi; câu tư vấn vẫn dùng 2 lượt AI chọn nguồn; shortlist có thể bỏ sót tài liệu chưa được yêu cầu mở. Chưa có thống kê độ chính xác trên bộ câu rộng hoặc số tiền billed/turn. Server trang thử hiện ở localhost:8765, PID 30616.
- **Bước tiếp theo:** chờ người dùng xem phần 20; nếu tiếp tục, đánh giá bộ câu rộng và cải thiện nhận diện thuộc tính/chọn nguồn theo các ca sai thật.

---

# Trạng thái mới nhất — kiểm live ba nhánh nguồn (2026-10-13)

- **Mục tiêu hiện tại:** tách `related_only` thành nhãn nguồn liên quan nhưng thiếu, `uncertain` khi chưa xác nhận, `irrelevant` khi chứng minh sai xe hoặc structured field.
- **Việc đã hoàn thành:** cập nhật đường live, trace và trang thử; khởi động lại server localhost mới PID 27808; chạy ba câu API live: ABS → `uncertain`, học sinh → `related_only`, ABS kèm giá → `none` do `invalid_read_request`. Kiểm cục bộ 4 ca `classify_related`: 4/4 đúng nhãn dự kiến; `irrelevant` chưa xuất hiện live. Chi tiết ở `chat_cli_lab/description/20a_related_source_states.md`.
- **Việc đang làm:** bàn giao kết quả kiểm theo yêu cầu.
- **File đã sửa/tạo:** `parse.py`, `source_answers.py`, `logic.py`, `jev_faq_lab_server.py`, `jev_faq_lab.html`, bộ tài liệu 20a và `WORK_STATUS.md` trong `chat_cli_lab`.
- **Quyết định quan trọng:** chỉ đánh giá nguồn đã chọn; không suy ra toàn bộ dữ liệu có hay không có đáp án.
- **Lỗi/vấn đề còn tồn tại:** `irrelevant` chưa quan sát live; planner có ca `invalid_read_request`; câu không trích được thuộc tính còn giữ `related_only`; payload planner lớn và chưa có shortlist/coverage phần 20. Không có chi phí billed/turn.
- **Bước tiếp theo:** xử lý giới hạn retrieval/`invalid_read_request` trong phần kế tiếp; đo các nhãn trên bộ câu live rộng hơn nếu được yêu cầu.

---

# Giải thích cách code tìm dữ liệu hiện tại (2026-10-13)

- **Mục tiêu hiện tại:** giải thích phần nào của truy xuất nguồn do code làm và phần nào do AI làm.
- **Việc đã hoàn thành:** đọc `DataSource`, `evidence_pool`, `turn_context`, `source_context`, `providers.plan_sources` và `faq_exact`. Dữ liệu lấy từ `data_v4` structured/policies/RAG/source registry; code tạo record có ID/xe/field/điều kiện/nguồn; xác định xe bằng alias/câu trước; gửi catalog theo scope và index tài liệu còn lại; AI chọn ID theo nghĩa; code kiểm ID, điều kiện và nguồn. FAQ exact/alias đã kiểm là nhánh cache riêng, trang full bỏ qua.
- **Việc đang làm:** bàn giao giải thích; không sửa runtime hoặc gọi API.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md`.
- **Quyết định quan trọng:** hiện chưa có semantic retrieval/embedding shortlist riêng; code xác minh danh tính/scope nguồn nhưng không chứng minh tài liệu trả đúng thuộc tính người dùng hỏi. Vì thế AI có thể chọn tài liệu tính năng chung cho ABS.
- **Lỗi/vấn đề còn tồn tại:** phần 20 shortlist/coverage chưa triển khai; nguồn catalog/index lượt đầu còn lớn, selected ID liên quan chung có thể không trả câu hỏi.
- **Bước tiếp theo:** nếu tiếp tục triển khai, phần 20 thêm shortlist theo xe/thuộc tính/chủ đề, mở đúng nguồn và ghi mức coverage; phần 21 mới dùng coverage để diễn đạt tự nhiên.

---

# Kế hoạch đáp án tự nhiên như ví dụ ABS (2026-10-13)

- **Mục tiêu hiện tại:** mô tả chính xác cách code tạo câu trả lời ngắn, tự nhiên và bám data P-148 như ví dụ ABS người dùng vừa thấy.
- **Việc đã hoàn thành:** bổ sung vào `PLAN_CHAT_TU_NHIEN_CHI_PHI.md` hợp đồng `direct|partial|no_evidence|clarify|social`, dữ liệu đầu vào/coverage, JSON nội bộ claim→evidence ID, quy tắc link và FAQ, fallback đúng chủ đề, ví dụ ABS/Evo/học sinh/giá/chào hỏi, và vị trí sửa code theo phần 20–23.
- **Việc đang làm:** bàn giao kế hoạch; chưa sửa runtime cho hợp đồng đáp án tự nhiên, chưa chạy API/test.
- **File đã sửa/tạo:** `chat_cli_lab/PLAN_CHAT_TU_NHIEN_CHI_PHI.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** “không thấy thông tin xác nhận” khác “đã xác minh là không có”; chỉ nói đã kiểm toàn bộ Data v4 khi bước retrieval có coverage thật. Nguồn chỉ gắn vào claim được nguồn chứng minh; không đưa tài liệu chung lên chỉ để có link.
- **Lỗi/vấn đề còn tồn tại:** `coverage` và answer contract chưa có trong code; phần 19 vẫn chưa được đo live về call/token và phần 20 shortlist chưa triển khai.
- **Bước tiếp theo:** theo trình tự AGENT.md, nghiệm thu phần 19 rồi làm phần 20 tạo shortlist/coverage; phần 21 mới thay đáp án chung, phần 22 xử lý chào hỏi, phần 23 đo chi phí.

---

# Cách trả lời câu hỏi ABS bằng dữ liệu hiện có (2026-10-13)

- **Mục tiêu hiện tại:** cho người dùng thấy câu trả lời tự nhiên cho “Xe nào có ABS?” khi chỉ dùng data P-148.
- **Việc đã hoàn thành:** tìm `ABS`, “chống bó cứng”, các cách viết tiếng Anh tương ứng trong `data_v4` và `chat_cli_lab/state/faq.json`; không thấy fact xác nhận mẫu xe có ABS. Có thông tin loại phanh ở dữ liệu xe, nhưng không suy thành ABS.
- **Việc đang làm:** bàn giao cách diễn đạt ngắn trong chat; không sửa runtime hay gọi API.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md`.
- **Quyết định quan trọng:** trả “chưa có thông tin xác nhận” thay vì khẳng định “không xe nào có”; không gắn nguồn không chứng minh ABS.
- **Lỗi/vấn đề còn tồn tại:** nguồn chính thức bên ngoài data có thể có thông tin mới; lượt này chỉ đối chiếu data P-148 hiện tại.
- **Bước tiếp theo:** nếu người dùng muốn tra mẫu cụ thể, kiểm nguồn chính thức của mẫu đó hoặc bổ sung fact ABS có dẫn nguồn vào data.

---

# Kết quả ABS từ người dùng và trace chi phí phần 19 (2026-10-13)

- **Mục tiêu hiện tại:** đánh giá kết quả “Xe nào có ABS?” và làm rõ số lượt chọn nguồn sau thay đổi phần 19.
- **Việc đã hoàn thành:** người dùng cung cấp trace live: Jev `vehicle_info` 0,98, planner `related_only` với 5 tài liệu tính năng, Writer không gọi, đáp án thiếu dữ liệu, FAQ không lưu. Thêm `source_context` tóm tắt vào API trang thử gồm số planner/repair call, record/index/ký tự/usage từng lượt và lý do dừng; khởi động lại server localhost cổng 8765 để nạp code mới.
- **Việc đang làm:** chưa có kết quả chạy lại câu ABS sau khi trace mới được thêm; không tự kết luận token/tiền tiết kiệm.
- **File đã sửa/tạo:** `chat_cli_lab/jev_faq_lab_server.py`, `chat_cli_lab/task/19_bounded_source_context.md`, `chat_cli_lab/description/19_bounded_source_context.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** chưa có fact ABS trong các tài liệu đã chọn thì không nêu mẫu xe có ABS. Năm ID tài liệu chung cho thấy chọn nguồn còn rộng; xử lý shortlist ở phần 20, không sửa lan trong phần 19.
- **Lỗi/vấn đề còn tồn tại:** trace người dùng dán trước khi thêm đo nên không chứng minh được số request/kích thước hiện tại; chưa có chi phí billed/turn, mới có usage và kích thước payload.
- **Bước tiếp theo:** khi người dùng chạy lại cùng câu, đọc `source_context.planner_calls/stages/stop_reason/repair_calls` để đối chiếu phần 19. Phần 20 chỉ bắt đầu sau khi bàn giao phần hiện tại.

---

# Khôi phục trang thử lỗi Failed to fetch (2026-10-13)

- **Mục tiêu hiện tại:** trang `http://127.0.0.1:8765/` gửi câu học sinh nhưng trình duyệt báo `Failed to fetch`.
- **Việc đã hoàn thành:** xác nhận server trước không hiện socket nghe cổng 8765 từ môi trường truy cập của trang; localhost request trả lỗi quyền socket. Dừng phiên server cũ, khởi động lại server ở môi trường có thể phục vụ localhost, kiểm `/api/health` trả `{"jev_ready":true,"ai_writer_enabled":true}`.
- **Việc đang làm:** server mới đang chạy ở cổng 8765; chưa gửi câu học sinh qua API live, nên chưa có kết quả Jev/planner/Writer sau khi kết nối được khôi phục.
- **File đã sửa/tạo:** `WORK_STATUS.md`; không sửa runtime trong lượt xử lý kết nối.
- **Quyết định quan trọng:** `Failed to fetch` xảy ra trước luồng Jev/nguồn/FAQ; không quy nó thành lỗi phân loại hoặc chứng cứ. Chỉ kết luận server đã phản hồi health, chưa kết luận câu học sinh đã được trả đúng.
- **Lỗi/vấn đề còn tồn tại:** trình duyệt đang mở có thể cần refresh; phần 19 vẫn chưa kiểm live. Khi server đóng, trang sẽ lại không thể fetch.
- **Bước tiếp theo:** người dùng refresh trang và gửi lại câu; nếu còn lỗi, đọc response/trace mới để phân biệt lỗi API và lỗi logic.

---

# Bắt đầu triển khai kế hoạch chat tự nhiên — phần 19 (2026-10-13)

- **Mục tiêu hiện tại:** viết kế hoạch chi tiết và xử lý nhánh tự gửi toàn corpus gây request lớn.
- **Việc đã hoàn thành:** tạo `PLAN_CHAT_TU_NHIEN_CHI_PHI.md` cùng spec/task/description phần 19; sửa `source_context.py` chỉ mở ID mục tiêu, tối đa ba lượt, không tự fallback full khi `related_only|none`, read ID/tool sai hoặc chưa đủ coverage; sửa prompt `providers.py` và giới hạn evidence trong lượt sửa ID ở `logic.py` vào các nguồn đã mở.
- **Việc đang làm:** code phần 19 đã sửa nhưng chưa nghiệm thu; server trang thử đã khởi động lại ở cổng 8765 để nạp code Python mới. Các phần 20–23 chỉ ở mức kế hoạch.
- **File đã sửa/tạo:** `chat_cli_lab/PLAN_CHAT_TU_NHIEN_CHI_PHI.md`, `chat_cli_lab/spec/19_bounded_source_context.md`, `chat_cli_lab/task/19_bounded_source_context.md`, `chat_cli_lab/description/19_bounded_source_context.md`, `chat_cli_lab/source_context.py`, `chat_cli_lab/providers.py`, `chat_cli_lab/logic.py`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** giới hạn cả lượt sửa plan vì nó trước đây vẫn nhận pool full; nguồn chưa mở không làm fact; hết ngân sách mở nguồn thì trả none an toàn. Chưa đổi Jev/FAQ, mask/rule, Writer hay dữ liệu.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy test/compile/API live nên chưa xác nhận runtime mới; catalog và index lượt đầu vẫn có thể lớn. Dừng sớm ở `related_only` có thể tăng câu thiếu chứng cứ; cần shortlist phần 20 và đo chất lượng. Các thay đổi người dùng có sẵn trong repo được giữ nguyên.
- **Bước tiếp theo:** khi người dùng yêu cầu kiểm thử, kiểm đường bounded với câu ABS/học sinh/giá, số call và payload thật. Sau phần 19 mới làm shortlist phần 20 theo hướng dẫn một phần mỗi lượt.

---

# Phương án tổng thể giảm kẹt, tăng tự nhiên và kiểm soát chi phí (2026-10-13)

- **Mục tiêu hiện tại:** đề xuất một luồng thống nhất cho chào hỏi, hỏi thông tin xe, tư vấn thiếu điều kiện, thiếu chứng cứ và chi phí quy mô lớn.
- **Việc đã hoàn thành:** rà `source_context.py`, `source_recovery.py`, `logic.py`, `verified_cache.py` và trang thử. Xác nhận `related_only|none` có thể kích hoạt full corpus/retry đến ba lượt; source repair thêm một lượt; Writer/verifier có thể thêm lượt nữa. Trang thử `/api/full` dùng `require_jev=True` nên luôn bỏ FAQ. Bảng ViLao người dùng đưa cho thấy 10–15 ₫/request trong mẫu, không phải chi phí cả lượt hỏi.
- **Việc đang làm:** bàn giao kế hoạch theo thứ tự ưu tiên; chưa sửa runtime hoặc gọi API/test.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` cho trạng thái lập kế hoạch.
- **Quyết định quan trọng:** giữ mask/rule của leader, Jev phân loại, FAQ chỉ cache đã kiểm; thay hợp đồng đáp án thành social/direct/partial/no_evidence/clarify. Truy xuất nguồn theo shortlist và mở rộng có mục tiêu, không tự đổ toàn bộ corpus khi `related_only`; AI viết tự nhiên từ claim có ID chứng cứ, code kiểm số/xe/nguồn; reviewer AI chọn lọc. Chi phí tính trên turn, đặt trần request và token, phân biệt trang bỏ FAQ với luồng thường.
- **Lỗi/vấn đề còn tồn tại:** đây là phương án, chưa triển khai. Chưa có số liệu end-to-end về cost/turn, chất lượng trả lời hoặc tỷ lệ FAQ hit; mức 10–15 ₫/request từ 12 dòng người dùng cung cấp chỉ là mẫu.
- **Bước tiếp theo:** nếu triển khai, cập nhật spec/task Jev/FAQ và hợp đồng với owner planner/Writer trước; thực hiện từng phần nhỏ, đo route/quality/cost trên câu công khai, rồi mở cho nhiều người dùng sau khi đạt ngưỡng.

---

# Chi phí ViLao từ bảng billing người dùng cung cấp (2026-10-13)

- **Mục tiêu hiện tại:** tính lại chi phí ở quy mô lớn dựa trên hóa đơn ViLao thực mà người dùng dán.
- **Việc đã hoàn thành:** đọc 12 request `cx/gpt-6-luna` trong bảng: 9 request 10 ₫ và 3 request 15 ₫, tổng 135 ₫. Dữ liệu là theo request API, chưa ghép được thành các lượt hỏi hoàn chỉnh; có request đầu vào rất lớn (hơn 70K token) và cả request 285 token vẫn hiện 10 ₫.
- **Việc đang làm:** giải thích chi phí theo số request/lượt hỏi và phép nhân quy mô; không sửa runtime hoặc gọi API.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` cho trạng thái phân tích.
- **Quyết định quan trọng:** lấy billing ViLao người dùng cung cấp làm mốc dự toán gần thực tế hơn giá OpenAI trực tiếp; không suy 10 ₫ mỗi request thành 10 ₫ mỗi câu hỏi hoàn chỉnh. Chưa biết chi phí Jev và mapping nhiều request cho một lượt hỏi từ bảng này.
- **Lỗi/vấn đề còn tồn tại:** chưa có tổng billed cost/turn toàn luồng, tỷ lệ FAQ hit, số lượt gọi planner/Writer/verifier và phân phối độ dài input ở production.
- **Bước tiếp theo:** khi triển khai, log `conversation_turn_id`, số request, token và billed cost/turn để tính trung bình, p95 và dự báo theo traffic thực.

---

# Ước lượng chi phí kế hoạch chat tự nhiên (2026-10-13)

- **Mục tiêu hiện tại:** trả lời liệu chuyển chào hỏi và câu hỏi xe sang AI có tốn tiền quá không.
- **Việc đã hoàn thành:** kiểm model cấu hình là `gmm/cx/gpt-6-luna` qua `api.vilao.ai`, Jev riêng `typesafe/jev-1.13`; đọc số Jev 100 câu live API báo $0,00379877 và call path planner/Writer/verifier. Tra bảng giá GPT-6 Luna chính thức của OpenAI để làm ví dụ, nhưng chưa tìm được bảng giá công khai xác nhận cho endpoint Vilao.
- **Việc đang làm:** bàn giao nhận định và ví dụ chi phí có giả định; không gọi API hoặc sửa runtime.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` cho trạng thái phân tích.
- **Quyết định quan trọng:** không áp bảng giá OpenAI trực tiếp thành hóa đơn Vilao. Chào hỏi AI thêm một LLM call; FAQ hit không gọi AI; câu fact có thể tốn nhiều lượt planner/Writer/verifier. Nên giới hạn số call và input evidence, ghi usage/cost thực từng lượt trước khi triển khai rộng.
- **Lỗi/vấn đề còn tồn tại:** thiếu billing/pricing Vilao và đo A/B đầu-cuối cùng tập câu, nên chưa thể chốt USD thực tế mỗi lượt hay tổng tháng.
- **Bước tiếp theo:** nếu triển khai, thêm theo dõi cost/turn và giới hạn token/call; đo một tập câu công khai ở hai luồng trước khi quyết định ngân sách.

---

# Kế hoạch chuyển chat xe sang trả lời tự nhiên có nguồn (2026-10-13)

- **Mục tiêu hiện tại:** lập kế hoạch để AI xử lý tự nhiên câu hỏi về xe, tư vấn và chào hỏi; các khẳng định về xe bám dữ liệu P-148.
- **Việc đã hoàn thành:** đối chiếu runtime và spec/task Jev/FAQ. Xác nhận `smalltalk` hiện dừng ở code template, Jev `unclear`/xác suất thấp dừng trước AI, `related_only` chặn Writer trừ hai ngoại lệ riêng, Writer bị ràng buộc part/citation/semantic review. Kế hoạch đề xuất tách hội thoại khỏi fact, tách chứng cứ đủ/một phần/không có, để AI viết từ chứng cứ và code kiểm từng claim; giữ FAQ là cache đã xác minh.
- **Việc đang làm:** bàn giao kế hoạch trong chat; chưa sửa runtime, spec/task hoặc gọi AI.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` cho trạng thái lập kế hoạch.
- **Quyết định quan trọng:** yêu cầu mới của người dùng thay đổi quy tắc `smalltalk` dùng code template và Jev là hard gate trong spec/task 04; khi triển khai phải cập nhật hợp đồng này rõ ràng. Fact về sản phẩm cần ID nguồn hợp lệ, còn chào hỏi không cần nguồn. Kiến thức chung ngoài dữ liệu nếu dùng sẽ mang nhãn chưa kiểm chứng theo quyết định trước đó.
- **Lỗi/vấn đề còn tồn tại:** chưa đo chất lượng, chi phí/độ trễ hoặc tác động FAQ; chưa có implementation mới. Không thể hứa đầu ra giống hệt ChatGPT, chỉ có thể nhắm hội thoại tự nhiên với giới hạn dữ liệu và kiểm chứng.
- **Bước tiếp theo:** triển khai lần lượt hợp đồng phản hồi, route AI hội thoại, selector và Writer với kiểm chứng claim, dọn ngoại lệ cũ; sau đó đánh giá bằng ca cụ thể khi người dùng yêu cầu thực hiện/kiểm thử.

---

# Rà nguyên nhân luồng Jev → đáp án hay bị chặn (2026-10-13)

- **Mục tiêu hiện tại:** giải thích cho người dùng vì sao nhiều câu qua Jev vẫn không ra đáp án.
- **Việc đã hoàn thành:** đọc luồng FAQ precheck/Jev, source planner, `direct|related_only|none`, scope validation, Writer và nhánh tư vấn học sinh. Đối chiếu trace câu học sinh đã dán: Jev đúng nhãn, planner chọn 13 ID, `related_only` khiến Writer cũ không gọi; bản sửa mới chỉ mở trường hợp học sinh đủ catalog được chọn.
- **Việc đang làm:** bàn giao phân tích; không sửa runtime hoặc gọi API trong lượt này.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` cho trạng thái phân tích.
- **Quyết định quan trọng:** không coi confidence Jev 1,0 là độ đúng đáp án; `related_only` đang gộp hai trường hợp khác nhau. Phân biệt chặn thiếu fact thật (ABS) với câu có thể trả một phần và hỏi thêm (tư vấn học sinh).
- **Lỗi/vấn đề còn tồn tại:** bản vá tư vấn học sinh là nhánh hẹp; chưa có hợp đồng trả lời một phần dùng chung. Writer direct còn ràng buộc từng part và verifier; planner có thể chọn nguồn rộng. Chưa có kết quả live xác nhận bản sửa gần nhất.
- **Bước tiếp theo:** nếu được yêu cầu sửa kiến trúc, tách trạng thái “không có fact”, “có fact nhưng thiếu điều kiện”, “đủ chứng cứ”; cho Writer viết phần đã kiểm và câu hỏi bổ sung, giữ fact không liên quan ngoài đáp án, rồi kiểm từng ca cụ thể.

---

# Tư vấn xe cho học sinh khi chứng cứ chỉ ở mức related_only (2026-10-13)

- **Mục tiêu hiện tại:** câu “tôi là 1 học sinh nên mua xe nào” không dừng ở thông báo thiếu dữ liệu khi AI đã chọn thông số catalog của các mẫu ứng viên.
- **Việc đã hoàn thành:** đọc trace người dùng và code nhánh `related_only`; thêm nhánh riêng cho `recommend_vehicle` cùng hồ sơ học sinh, lấy tối đa ba mẫu do planner đã chọn, đưa tên/giá/tốc độ có nguồn cho Writer diễn đạt ngắn; hỏi tuổi, ngân sách và quãng đường trước khi kết luận. Không lưu câu tư vấn theo hồ sơ vào FAQ. Cập nhật README.
- **Việc đang làm:** đã sửa code và tài liệu; server localhost đã khởi động lại ở cổng 8765 và nạp code mới. Chưa chạy test hoặc gọi API live trong lượt này vì người dùng chưa yêu cầu kiểm thử.
- **File đã sửa/tạo:** `chat_cli_lab/logic.py`, `chat_cli_lab/README.md`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** giữ route `related_only`, không suy điều kiện lái xe hay mức phù hợp từ tốc độ/giá. Nhánh này chỉ dành cho câu tư vấn học sinh có catalog được chọn; câu hỏi tính năng như ABS vẫn nhận thông báo thiếu dữ liệu. Link lấy từ metadata của các fact thực sự dùng; chỉ mở nguyên văn khi yêu cầu.
- **Lỗi/vấn đề còn tồn tại:** chưa xác nhận đầu ra UI hoặc provider sau sửa. Nếu planner không chọn tên và ít nhất một thông số cùng mẫu, nhánh này vẫn trả thông báo thiếu dữ liệu; nếu Writer bị từ chối, hiển thị các fact catalog đã chọn dưới dạng ngắn.
- **Bước tiếp theo:** khi có yêu cầu kiểm thử, dùng nút Jev → đáp án với câu học sinh cùng câu ABS để xác nhận hai nhánh.

---

# Gộp link nguồn trùng ở trang thử (2026-10-13)

- **Mục tiêu hiện tại:** đáp án nhiều fact cùng nguồn chỉ hiện URL đó một lần, không còn marker `[2]` khó hiểu.
- **Việc đã hoàn thành:** sửa `jev_faq_lab.html` thu marker citation, giữ nguyên nội dung fact và liệt kê nguồn duy nhất dưới đáp án theo URL; nguồn không có URL hiện tên và ghi rõ không có link. Nguồn chi tiết cũng gộp link trùng. Đồng bộ README và description.
- **Việc đang làm:** đã hoàn tất thay đổi hiển thị; HTML được server đọc lại khi refresh, không cần khởi động lại Python.
- **File đã sửa/tạo:** `chat_cli_lab/jev_faq_lab.html`, `chat_cli_lab/README.md`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** chỉ gộp theo URL khi hiển thị; không thay citation/source ID hoặc gán URL sản phẩm cho nguồn nội bộ không có link. Nguồn chi tiết vẫn có metadata đầy đủ khi người dùng yêu cầu.
- **Lỗi/vấn đề còn tồn tại:** chưa kiểm trực tiếp UI hoặc chạy test sau sửa theo chỉ dẫn cấp trên. Đáp án có thể vẫn dài khi AI chọn nhiều fact; lượt này chỉ xử lý trùng link.
- **Bước tiếp theo:** người dùng refresh trang và xem lại câu Evo/Amio; nếu cần rút ngắn số fact, xử lý riêng chọn nội dung theo câu hỏi gốc.

---
# Kiến thức chung cho so sánh xe điện–xe xăng (2026-10-13)

- **Mục tiêu hiện tại:** xử lý câu “xe điện có ích lợi gì so với xe xăng” khi dữ liệu P-148 không có chứng cứ trực tiếp và planner chọn tài liệu nhầm lẫn chung.
- **Việc đã hoàn thành:** xác nhận dữ liệu structured/RAG không có lợi ích so sánh; hai FAQ gần nhất chỉ là `review_only` về thiếu dữ liệu chi phí. Người dùng chọn cho AI dùng kiến thức chung có nhãn chưa kiểm chứng. Thêm `general_comparison` cho câu định tính, tổng quát có intent `compare_with_gasoline`; chặn số, URL, hãng, mẫu xe, không gắn citation/không lưu FAQ. Không hiển thị nguồn chi tiết từ selection `related_only` vì đáp án không dùng nguồn đó. Cập nhật README và description.
- **Việc đang làm:** server localhost đã khởi động lại ở cổng 8765 và nạp code mới; chưa gọi API live hoặc chạy test sau sửa.
- **File đã sửa/tạo:** `chat_cli_lab/providers.py`, `chat_cli_lab/logic.py`, `chat_cli_lab/README.md`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** chỉ dùng kiến thức chung khi câu hỏi định tính, không có mẫu xe hoặc tham số định lượng; nội dung được gắn nhãn chưa kiểm chứng, không đưa vào FAQ hay giả làm nguồn P-148. Câu về xe/chi phí cụ thể vẫn yêu cầu chứng cứ.
- **Lỗi/vấn đề còn tồn tại:** chưa xác nhận đầu ra thực từ provider; nếu AI không tuân JSON/giới hạn, fallback vẫn là thông báo thiếu dữ liệu. Không có nguồn xác minh lợi ích trong kho P-148.
- **Bước tiếp theo:** người dùng refresh trang và thử lại câu hỏi; nếu muốn đánh giá chất lượng, chạy kiểm live theo yêu cầu riêng.

---
# So chi phí Jev và gọi AI trực tiếp (2026-10-13)

- **Mục tiêu hiện tại:** trả lời câu hỏi liệu bỏ Jev để gọi AI trực tiếp có tiết kiệm hơn luồng hiện tại không.
- **Việc đã hoàn thành:** đọc số lượt gọi trong `source_context.py`, `source_recovery.py`, `providers.py` và số Jev live đã ghi. FAQ hit không gọi model; FAQ miss hiện có Jev, planner 1–3 lượt, có thể repair 1 lượt, Writer direct 1 lượt và verifier khi viết lại. Jev 100 câu trước có chi phí API báo $0,00379877, trung bình khoảng $0,000038/câu Jev riêng; chưa có phép đo đồng bộ chi phí đầu-cuối hoặc phương án AI trực tiếp.
- **Việc đang làm:** bàn giao so sánh định tính; không sửa runtime hoặc chạy benchmark.
- **File đã sửa/tạo:** `WORK_STATUS.md` cho trạng thái phân tích.
- **Quyết định quan trọng:** bỏ Jev nhưng giữ planner/Writer chỉ tiết kiệm một Jev call; một AI call đọc toàn kho dữ liệu có thể tốn hơn, tùy input tokens. Không khẳng định phương án nào rẻ nhất khi chưa đo cùng câu và cùng tiêu chí chất lượng.
- **Lỗi/vấn đề còn tồn tại:** thiếu usage/cost end-to-end trên cùng tập câu sau sửa Writer; giá thực tế phụ thuộc endpoint/model/cached tokens.
- **Bước tiếp theo:** nếu người dùng muốn quyết định kiến trúc, đo A/B cùng tập câu công khai với hai route và so cost, latency, nguồn đúng, câu trả lời có chứng cứ.

---
# Rút gọn đáp án và nguồn theo yêu cầu (2026-10-13)

- **Mục tiêu hiện tại:** từ dữ liệu đã chọn, Writer chỉ viết phần cần cho câu hỏi; link nguồn hiển thị ngắn cạnh đáp án; nguyên văn nguồn chỉ mở khi người dùng yêu cầu.
- **Việc đã hoàn thành:** sửa prompt Writer và guard `concise` cho luồng source trực tiếp; `related_only` trả thiếu chứng cứ ngắn thay vì in 5 tài liệu không trả lời ABS; fallback Writer ngắn; API đưa `source_details` riêng; HTML chuyển marker citation thành URL có thể bấm và chỉ hiện nội dung tài liệu khi bấm `Xem nguồn chi tiết` hoặc nhập `nguồn chi tiết`; cập nhật README và description.
- **Việc đang làm:** server localhost đã khởi động lại ở cổng 8765 và nạp code Python mới; chưa kiểm live sau thay đổi.
- **File đã sửa/tạo:** `chat_cli_lab/logic.py`, `chat_cli_lab/natural_writer.py`, `chat_cli_lab/providers.py`, `chat_cli_lab/jev_faq_lab_server.py`, `chat_cli_lab/jev_faq_lab.html`, `chat_cli_lab/README.md`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** Jev/FAQ không đổi; các tài liệu `related_only` giữ trong phần nguồn chi tiết, không coi là chứng cứ trả lời. AI chỉ được bỏ chi tiết ngoài chủ đề, không tạo fact/URL; code gắn link từ metadata. FAQ proof giữ cờ `concise` để replay.
- **Lỗi/vấn đề còn tồn tại:** chưa có kiểm thử hoặc kết quả API sau sửa; đường Writer direct có thể bị verifier từ chối và hiện fallback ngắn. Cần đánh giá thêm chất lượng tóm tắt trực tiếp ở lượt riêng nếu người dùng yêu cầu.
- **Bước tiếp theo:** người dùng refresh trang và kiểm câu ABS cùng một câu có chứng cứ trực tiếp; khi được yêu cầu kiểm thử, ghi kết quả thật vào description.

---
# Phân tích kết quả “Xe nào có ABS?” trên trang thử (2026-10-13)

- **Mục tiêu hiện tại:** xác định vì sao nút Jev → đáp án bỏ FAQ trả danh sách dài, `related_only` và Writer bị từ chối.
- **Việc đã hoàn thành:** đọc câu gốc và trace người dùng dán; đối chiếu `logic.py`, `source_answers.py`, `natural_writer.py`, prompt Writer và 5 chunk thực được chọn. Jev gọi và nhận `vehicle_info` 0,98; FAQ bị bỏ qua đúng cấu hình. Cả 5 chunk được chọn không nhắc ABS; tìm trong structured vehicles, RAG processed và FAQ thật không thấy ABS/chống bó cứng. Planner chọn các tài liệu tính năng chung ở mức `related_only`. Writer bị validator từ chối vì proposal có URL/citation; code fallback in nguyên nhiều chứng cứ và citation gắn bởi code. FAQ không lưu vì đáp án chưa được kiểm chứng.
- **Việc đang làm:** bàn giao phân tích; không sửa runtime/dữ liệu và không gọi API mới.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` cho trạng thái phân tích.
- **Quyết định quan trọng:** không suy “phanh đĩa/phanh cơ” thành có hoặc không có ABS; xác suất Jev 0,98 chỉ là xác suất phân loại intent, không phải độ đúng đáp án. Thiếu dữ liệu ABS là nút thắt chính; việc chọn 5 tài liệu chung và fallback dài là vấn đề trình bày/chọn nguồn riêng.
- **Lỗi/vấn đề còn tồn tại:** chưa có chứng cứ ABS trong dữ liệu runtime; trace không lưu proposal Writer nên không xác định chính xác URL hay ký hiệu trích dẫn nào do Writer tạo. Prompt Writer yêu cầu giữ mọi fact trong tài liệu, trong khi validator cấm URL/citation ở text; 5 nguồn đều chứa URL trong text, tạo xung đột khi viết lại.
- **Bước tiếp theo:** nếu người dùng yêu cầu sửa, ưu tiên policy khi câu hỏi đòi thuộc tính cụ thể mà không có fact trực tiếp: trả thiếu dữ liệu ngắn và không liệt kê tài liệu không chứng minh ABS; sau đó tách metadata URL khỏi text gửi Writer và kiểm lại trên câu mẫu.

---
# Trang thử Jev → đáp án bỏ FAQ (2026-10-13)

- **Mục tiêu hiện tại:** thêm lựa chọn chạy từ Jev qua AI chọn nguồn, kiểm chứng và viết đáp án, luôn bỏ qua FAQ.
- **Việc đã hoàn thành:** người dùng cho phép gửi câu hỏi và catalog/RAG P-148 cần thiết tới API AI cấu hình trong `.env`; thêm `/api/full` gọi `ChatLab.answer(..., require_jev=True)` bằng Writer thật; thêm nút thứ ba và cập nhật README. Đã thử hai câu công khai live, ghi kết quả vào description; reset và hash FAQ gốc đã kiểm.
- **Việc đang làm:** đã xong phần bổ sung UI; server localhost vẫn chạy ở cổng 8765 để người dùng kiểm trực tiếp.
- **File đã sửa/tạo:** `chat_cli_lab/jev_faq_lab_server.py`, `chat_cli_lab/jev_faq_lab.html`, `chat_cli_lab/README.md`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** đường đầy đủ luôn đặt `require_jev=True`, độc lập với checkbox; giữ Writer và trạng thái phiên riêng khỏi nút boundary. Tool execution giữ đúng cấu hình CLI live hiện hành (`tools_enabled=False`), không sửa phần của leader.
- **Lỗi/vấn đề còn tồn tại:** hai câu live chưa tạo đáp án trực tiếp có chứng cứ: ca giá planner trả `none`; ca tầm hoạt động chỉ có nguồn `related_only`; Writer rewrite bị validator từ chối `rewrite changed number` và fallback an toàn. Đây là hành vi của planner/Writer hiện hành, chưa sửa trong phần UI này.
- **Kiểm chứng cuối:** GET trang chứa nút/endpoint mới; health có Jev và AI key; reset 200; hai lượt live đều Jev called và FAQ skipped; FAQ gốc SHA-256 không đổi (`717AF58A0F3F85D85C48A200F68C3DDC5C7A21F97C64E654CF595107E03D7644`). Chi tiết ở description.
- **Bước tiếp theo:** người dùng refresh trang `http://127.0.0.1:8765/` và dùng nút “Jev → đáp án, bỏ FAQ”; nếu đánh giá chất lượng đáp án, chuyển riêng hai ca planner/Writer cho owner phần đó.

---
# Giao diện kiểm tra Jev/FAQ cục bộ (2026-10-13)

- **Mục tiêu hiện tại:** tạo HTML đơn giản chạy live để nhập câu, xem Jev riêng hoặc luồng FAQ→Jev→AI và trace; không để API key trong trình duyệt.
- **Việc đã hoàn thành:** tạo trang HTML và server localhost; dùng bản sao FAQ tạm, không ghi FAQ thật; hai đường Jev riêng và FAQ→Jev; cập nhật README và nhật ký. Đã mở yêu cầu hiển thị trang trong Codex.
- **Việc đang làm:** không còn sửa trong phạm vi an toàn; server localhost đang chạy ở cổng 8765 để người dùng kiểm trực tiếp.
- **File đã sửa/tạo:** `chat_cli_lab/jev_faq_lab.html`, `chat_cli_lab/jev_faq_lab_server.py`, `chat_cli_lab/README.md`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** bind `127.0.0.1`; Jev riêng không dùng context hội thoại; FAQ→Jev dùng `ChatLab._classify_turn` hiện hành với dummy Writer không có phương thức AI; checkbox buộc Jev chỉ giả lập tín hiệu ưu tiên upstream. UI hiển thị rõ AI chọn nguồn/viết chưa chạy.
- **Lỗi/vấn đề còn tồn tại:** auto-review từ chối thử luồng đầy đủ vì payload catalog/RAG nội bộ sẽ gửi tới API AI ngoài mà yêu cầu chưa cho phép rõ. Đã gỡ endpoint AI khỏi trang; muốn bật kiểm end-to-end cần người dùng phê duyệt việc gửi payload đó. Câu ABS hiện thiếu chứng cứ trong Data v4 đã xử lý.
- **Kiểm chứng cuối:** GET HTML và health 200; Jev riêng câu ABS → `vehicle_info`; FAQ miss ABS → `jev_classified` và Jev called; FAQ hit “Xe nào rẻ nhất?” → Jev not called; `/api/chat` khóa 404; reset 200; SHA-256 FAQ thật không đổi. Chi tiết ở `description/04_jev_decision.md`.
- **Bước tiếp theo:** người dùng mở `http://127.0.0.1:8765/` hoặc tự chạy `python -B jev_faq_lab_server.py` nếu server đã dừng; nếu muốn kiểm AI trả đáp án đầu-cuối, cần duyệt việc gửi catalog/RAG nội bộ tới API ngoài.

---
# Jev/FAQ — chốt luồng lấy chứng cứ sau Jev (2026-10-13)

- **Mục tiêu hiện tại:** thực hiện luồng người dùng vừa xác nhận: FAQ verified exact trước Jev; Jev chỉ gắn intent; AI chọn nguồn theo câu gốc/context/hint; code kiểm và Writer diễn đạt từ nguồn.
- **Việc đã hoàn thành:** đối chiếu code hiện hành: `logic.py` đã làm FAQ precheck, Jev intent, gửi `intent_hint` advisory + câu gốc/context đến `plan_with_context`; `source_context.py` mở chứng cứ theo đợt; `source_answers.py` kiểm ID/scope; `_source_answer` viết từ nguồn đã chọn. Chốt trong `providers.py`/spec/task rằng hỏi “xe nào có tính năng” là `vehicle_info`, xin tư vấn nên mua xe nào là `recommend_vehicle`.
- **Việc đang làm:** ghi log giới hạn nguồn và bàn giao; không sửa phần source planner hoặc data do leader sở hữu.
- **File đã sửa/tạo lượt này:** `chat_cli_lab/providers.py`, `chat_cli_lab/spec/04_jev_decision.md`, `chat_cli_lab/task/04_jev_decision.md`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** không tạo mapping cứng intent→đáp án/FAQ; câu gốc vẫn quyết định chọn chứng cứ. Không sửa nhãn đối chiếu của 100 câu sau khi xem output.
- **Lỗi/vấn đề còn tồn tại:** ví dụ ABS hiện không có chứng cứ ABS trong `data_v4/structured/vehicles.json` hoặc `data_v4/rag/processed/rag_chunks.jsonl`; FAQ 302 mục hiện không có câu ABS. Không có căn cứ để trả tên xe có ABS. Chưa chạy live end-to-end hay test sau sửa mô tả Jev.
- **Bước tiếp theo:** nếu cần trả tên xe có ABS, owner dữ liệu/nguồn cung cấp chứng cứ kiểm chứng; chỉ sau đó có thể đánh giá câu trả lời đầu-cuối. Jev/FAQ không tự tạo dữ kiện.

---
# Jev — đánh giá live 100 câu mới (2026-10-13)

- **Mục tiêu hiện tại:** đo Jev intent trực tiếp trên 100 câu mới, chia đều đồng nghĩa, khác nghĩa, lỗi gõ và so sánh; không kiểm FAQ/LLM đầu-cuối.
- **Việc đã hoàn thành:** đọc code/spec/task hiện hành; soạn trước 100 câu và nhãn đối chiếu tạm, kiểm 100 câu duy nhất/25 mỗi nhóm/14 nhãn/không trùng nguyên văn bộ 32; gọi Jev live 100 câu, thử lại 2 lỗi provider đúng một lần; phân tích 6 ca lệch và ghi log thật vào `description/04_jev_decision.md`. Nhãn “xe nào có ABS” theo xác nhận mới của người dùng là `vehicle_info`.
- **Việc đang làm:** không còn lượt gọi API hay sửa code trong task này; đã kiểm kết quả và bàn giao.
- **File đã sửa/tạo:** `chat_cli_lab/description/jev_100_cases_20261013.json`, `chat_cli_lab/description/jev_100_live_20261013.json`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** nhãn do người đánh giá đặt trước API, chưa được team duyệt; dữ liệu công khai/tổng hợp, context rỗng; giữ nguyên Jev runtime và FAQ. Không tính lượt đầu thất bại DNS trong sandbox là sai intent.
- **Lỗi/vấn đề còn tồn tại:** 100/100 kết quả hợp lệ cuối, 94/100 trùng nhãn đối chiếu tạm, 97/100 qua cổng; 6 ca lệch gồm 3 ranh giới có thể cần team duyệt. Không có nhãn độc lập hay kiểm end-to-end.
- **Kiểm chứng cuối:** JSON kết quả đối chiếu SHA-256 của file case, 25 câu mỗi nhóm, đủ 14 nhãn; usage 90.447 input + 14.607 output tokens, cost $0,00379877 cho 100 kết quả hợp lệ. Hai provider error tạm thời được retry một lần và giữ dấu vết.
- **Bước tiếp theo:** team duyệt ranh giới feature lookup/compare, deposit/installment, chi phí/so xe xăng; nếu sửa mô tả Jev thì kiểm trên tập mới chưa dùng để sửa.

---
# Jev/FAQ — sửa cổng xác suất và mô tả nhãn (2026-10-13)

- **Mục tiêu hiện tại:** thực hiện phương án Jev/FAQ đã ghi, căn theo PL và kết quả 32 câu live; giữ phần rule/LLM của leader tách riêng.
- **Việc đã hoàn thành:** đổi Jev adapter/router sang cổng `intent_probability` (ngưỡng `INTENT_PROB_MIN` 0,6), giữ `api_confidence` chỉ chẩn đoán; cho phép thiếu confidence riêng; hint gửi hai số tách biệt. Làm rõ mô tả mua xe thiếu slot, thời gian sạc/chính sách pin, hậu mãi chung. Sửa `NameError` ở nhánh AI sau FAQ miss. Cập nhật spec/task/README/luồng và chạy lại đúng 32 câu live development.
- **Việc đang làm:** không còn code Jev/FAQ đang sửa; ghi log kết quả và bàn giao. Không có holdout độc lập.
- **File đã sửa/tạo lượt này:** `chat_cli_lab/providers.py`, `chat_cli_lab/logic.py`, `chat_cli_lab/main.py`, `chat_cli_lab/tests/test_jev_upstream_priority.py`, `chat_cli_lab/spec/04_jev_decision.md`, `chat_cli_lab/task/04_jev_decision.md`, `chat_cli_lab/README.md`, `chat_cli_lab/LOGIC_AND_JEV.md`, `chat_cli_lab/PLAN_JEV_THEO_PL.md`, `chat_cli_lab/description/04_jev_decision.md`, `chat_cli_lab/description/jev_intent_live_after_fix_20261013.json` (mới), `WORK_STATUS.md`.
- **Quyết định quan trọng:** vẫn 14 intent theo PL; FAQ precheck không đổi. Không tự chốt nhãn “Xe nào có ABS?” hoặc sửa mask/rule, multi-intent và tồn kho thuộc phần khác. 32 câu là development, không dùng làm accuracy holdout.
- **Lỗi/vấn đề còn tồn tại:** `eval/golden/intent_cases.json` rỗng, chưa đo holdout. `rec_abs` còn khác mapping; `gap_profile`/`gap_inventory` vẫn dưới ngưỡng. Bộ rule/session, xử lý nhiều ý và khả năng tồn kho real-time cần owner phần khác kiểm; không có kết luận end-to-end.
- **Kiểm chứng cuối:** targeted mock tests 18/18 OK; 32/32 Jev live response hợp lệ; 25/26 câu có nhãn đối chiếu trùng (trước 23/26), 30/32 qua cổng (trước 27/32), API usage 0,00121288 USD. `git diff --check` exit 0, chỉ cảnh báo LF/CRLF. Không chạy full suite vì bộ test cũ đã bị dọn theo yêu cầu trước.
- **Bước tiếp theo:** team chốt nhãn chồng lấn và cung cấp tập độc lập nếu cần accuracy holdout; owner rule/LLM kiểm profile, multi-intent, tồn kho. Không thêm nhãn hay sửa các phần đó khi chưa có hợp đồng chung.

---
# Jev/FAQ — phương án khắc phục sau live eval (2026-10-13)

- **Mục tiêu hiện tại:** lập phương án cụ thể cho sai lệch gate và các ranh giới nhãn Jev sau 32 câu live, theo đúng phần Jev/FAQ và ownership PL.
- **Việc đã hoàn thành:** ghi đề xuất theo thứ tự và vị trí sửa vào `chat_cli_lab/spec/04_jev_decision.md` và `chat_cli_lab/task/04_jev_decision.md`; thêm nhật ký kế hoạch ở `chat_cli_lab/description/04_jev_decision.md`. Chọn giữ 14 intent làm mốc, sửa cổng xác suất theo PL trước, rồi chốt nhãn chồng lấn và đo holdout độc lập.
- **Việc đang làm:** không có code đang sửa; chờ người dùng quyết định triển khai phần 1 của phương án.
- **File đã sửa/tạo:** `chat_cli_lab/spec/04_jev_decision.md`, `chat_cli_lab/task/04_jev_decision.md`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** không tự thêm intent, đổi FAQ hoặc sửa phần rule/LLM của leader; giữ `api_confidence` chỉ như chẩn đoán nếu có, dùng xác suất nhãn được chọn để định tuyến theo PL khi triển khai. Bộ 32 câu là development, không phải holdout.
- **Lỗi/vấn đề còn tồn tại:** code chưa sửa gate; nhãn cho “Xe nào có ABS?”, bảo hành xe/bảo dưỡng/ưu đãi cần team chốt. `eval/golden/intent_cases.json` chưa có nhãn độc lập; profile/multi-intent/tồn kho cần kiểm với phần khác.
- **Kiểm tra:** lượt này chỉ lập phương án/tài liệu, không sửa runtime, không chạy test hoặc gọi API mới.
- **Bước tiếp theo cần làm:** triển khai mục 1 (gate xác suất ở adapter và router) khi người dùng yêu cầu, rồi tự kiểm bằng mock; sau đó xử lý ranh giới nhãn như mục 2/3.

---
# Jev live — đánh giá 14 intent (2026-10-13)

- **Mục tiêu hiện tại:** kiểm trực tiếp độ khớp intent của Jev và xem 14 nhãn có đủ bao quát các câu trong tài liệu P-148 hay không.
- **Việc đã hoàn thành:** gọi trực tiếp Jev live 32 câu đã có trong golden/baseline/FAQ/social/PL, không gửi PII; lưu kết quả từng câu ở `chat_cli_lab/description/jev_intent_live_20261013.json`; ghi phân tích trong `chat_cli_lab/description/04_jev_decision.md`. 26 câu ánh xạ trước sang 14 nhãn có 23/26 trùng nhãn (88,5% trên mẫu, không phải holdout); 6 probe riêng cho phạm vi nhãn. Dọn bản ghi lặp ở spec/task/description phần trước.
- **Việc đang làm:** không còn lời gọi live hoặc sửa runtime trong lượt đánh giá; chờ thảo luận cách xử lý ranh giới nhãn và cổng xác suất.
- **File đã sửa/tạo:** `chat_cli_lab/description/jev_intent_live_20261013.json` (mới), `chat_cli_lab/description/04_jev_decision.md`, `chat_cli_lab/spec/04_jev_decision.md`, `chat_cli_lab/task/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** giữ nhãn đối chiếu là mapping rà từ câu có sẵn, không gọi đó là holdout accuracy; không sửa 14 intent hoặc cổng Jev khi đang đánh giá. Chỉ test `JevIntentClient`, không suy kết quả cho FAQ/rule/LLM đầu-cuối.
- **Lỗi/vấn đề còn tồn tại:** bộ nhãn độc lập `eval/golden/intent_cases.json` vẫn rỗng; 3/26 câu không khớp mapping, trong đó 2 câu có thể có nhiều cách gán hợp lý. 5/32 lượt không qua ngưỡng confidence. PL yêu cầu gate theo xác suất nhãn lớn nhất, code hiện gate theo `confidence` riêng; ca tồn kho 0,61 so với 0,58 làm thay đổi kết quả. Các câu hồ sơ, nhiều ý, bảo hành xe, bảo dưỡng, ưu đãi, tồn kho chưa được 14 nhãn biểu diễn rõ; một số thuộc rule hoặc ngoài MVP.
- **Kiểm chứng:** 32/32 API response hợp lệ; 27/32 qua ngưỡng code; latency trung bình 737 ms, trung vị 666 ms; usage API 24.686 input + 4.667 output tokens, 0,00103681 USD. Mẫu này không đại diện lưu lượng thật.
- **Bước tiếp theo cần làm:** trao đổi với người sở hữu taxonomy để chốt các nhãn chồng lấn và cổng confidence/probability theo PL; khi có bộ nhãn độc lập đủ rộng mới đo accuracy holdout và ma trận nhầm lẫn.

---
# Jev/FAQ — hoàn tất boundary intent-only còn lại (2026-10-13)

- **Mục tiêu hiện tại:** hoàn tất phần Jev/FAQ theo luồng leader sau cờ ưu tiên từ mask/rule; chỉ đo chất lượng khi có nhãn thật.
- **Việc đã hoàn thành:** bỏ lần tra FAQ thứ hai sau Jev và đường helper không thể tới; social exact và FAQ grounded exact/verified-alias chỉ precheck một lần trên lượt độc lập an toàn; FAQ `complaint` không replay kể cả Jev gán nhầm; pending/revision/context/`require_jev=True` bỏ qua precheck. Cập nhật spec/task/luồng/README và 10 mock test mục tiêu đạt.
- **Việc đang làm:** không còn sửa code trong phần này; chờ trao đổi kết quả với người dùng.
- **File đã sửa/tạo ở lần này:** `chat_cli_lab/logic.py`, `chat_cli_lab/tests/test_jev_upstream_priority.py`, `chat_cli_lab/spec/04_jev_decision.md`, `chat_cli_lab/task/04_jev_decision.md`, `chat_cli_lab/PLAN_JEV_THEO_PL.md`, `chat_cli_lab/README.md`, `chat_cli_lab/LOGIC_AND_JEV.md`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** Jev chỉ phân loại intent, không chọn FAQ. FAQ hit chỉ ở precheck trước Jev và phải qua validator; Jev xong không tra lại FAQ. Không tự triển khai mask/rule hoặc gán nhãn đánh giá giả.
- **Lỗi/vấn đề còn tồn tại:** `eval/golden/intent_cases.json` rỗng; chưa có tập câu hỏi/context độc lập có nhãn để đo FAQ correct-hit rate hoặc Jev accuracy/confusion matrix. 302 FAQ (184 grounded, 118 review_only) chỉ là số mục tĩnh. Mask/rule bên ngoài chưa nối CLI. Các bộ test cũ đang bị xóa từ yêu cầu trước nên không có kết quả full suite; không gọi API live trong lần này.
- **Kiểm tra cuối:** `-B -m unittest discover -s chat_cli_lab/tests -p test_jev_upstream_priority.py -q` với Python bundled → 10/10 OK; `git diff --check` exit 0 (cảnh báo LF/CRLF, không lỗi whitespace).
- **Bước tiếp theo cần làm:** bàn lại luồng với người dùng; khi có bộ nhãn thật mới đo FAQ hit đúng và Jev phân loại theo 14 intent.

---
# Jev/FAQ — phần 1: nhận ưu tiên từ bộ mask/rule (2026-10-13)

- **Mục tiêu hiện tại:** tạo ranh giới để bộ mask/rule của team buộc một lượt đi Jev trước mọi FAQ; chưa triển khai mask/rule trong `chat_cli_lab`.
- **Việc đã hoàn thành:** `ChatLab.answer(message, require_jev=True)` truyền tín hiệu qua đường trả lời đến `_classify_turn`; bỏ qua FAQ chính và social FAQ cả trước/sau Jev; thiếu adapter Jev thì hỏi lại an toàn. Giá trị mặc định `False` giữ luồng CLI hiện có. Thêm mock test mới cho thứ tự gọi và nhánh lỗi; test lần đầu 4/5 đạt, một test setup thiếu `normalized_message`, đã sửa setup và chạy lại 5/5 đạt.
- **Việc đang làm:** không còn việc trong phần 1; dừng trước phần 2 theo yêu cầu làm từng phần.
- **File đã sửa/tạo trong phần này:** `chat_cli_lab/logic.py`, `chat_cli_lab/tests/test_jev_upstream_priority.py`, `chat_cli_lab/spec/04_jev_decision.md`, `chat_cli_lab/task/04_jev_decision.md`, `chat_cli_lab/PLAN_JEV_THEO_PL.md`, `chat_cli_lab/README.md`, `chat_cli_lab/LOGIC_AND_JEV.md`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** chỉ nhận tín hiệu ưu tiên `require_jev` từ bên ngoài; lượt rule đã xử lý không gọi `ChatLab`. Không tự suy mask hoặc `amount_role`; CLI chưa nối module của người phụ trách mask/rule. Khi ưu tiên Jev, trace FAQ ghi `skipped_by_upstream_jev_priority` thay vì báo sai là cache miss.
- **Vấn đề còn tồn tại:** module mask/rule và hợp đồng gọi thật chưa có trong checkout; các phần tiếp theo là bỏ lookup FAQ lần hai trên luồng thường, chặn complaint theo intent FAQ, rồi đo hit/accuracy. Bộ test cũ trong `chat_cli_lab/tests` đã bị dọn từ trước lượt sửa này; chỉ test mới của phần 1 được tạo. Không gọi API live.
- **Kiểm tra cuối:** test mới 5/5 đạt sau thay đổi cuối cùng; `git diff --check` trên các file đang sửa của phần này không báo lỗi whitespace (chỉ cảnh báo LF/CRLF của Git). Không chạy full suite vì các bộ test cũ đã bị dọn khỏi checkout.
- **Bước tiếp theo:** khi người dùng yêu cầu tiếp, làm phần 2: bỏ lần tra FAQ sau Jev trên luồng thường; chưa thực hiện.

---
# Jev/FAQ theo flow leader — dọn legacy test (2026-10-13)

- **Mục tiêu hiện tại:** chỉ giữ Jev intent và FAQ exact/verified-alias theo flow leader; dọn code, suite và runner legacy Jev chọn FAQ.
- **Việc đã hoàn thành:** xóa Jev FAQ `JevClient`, FAQ-decision contract, `route_after_faq`, Writer equivalence review và social Jev probe. Xóa bộ suite/harness chuyên Jev FAQ selection/equivalence cùng các runner live chạy kiến trúc cũ; cập nhật các test còn giữ sang intent mock/FAQ exact. Viết lại `chat_cli_lab/PLAN_JEV_THEO_PL.md` theo flow đang chạy.
- **File đã xóa:** `evaluation16.py`, `live_baseline_runner.py`, `description/keyword_candidate_retrieval.md`; tests `test_jev_decision.py`, `test_faq_candidates.py`, `test_faq_equivalence.py`, `test_faq_gate_trace.py`, `test_evaluation16.py`; live runners cũ trong `chat_cli_lab/tests/` liên quan Jev FAQ/route/equivalence/source/tool. Log, JSONL đánh giá và FAQ thật được giữ.
- **Kiểm tra cuối phạm vi:** nhóm 11 module Jev/FAQ (intent, exact routing, FAQ hit/storage/reuse, feedback, social, contract, config, audit) → **141/141 OK**; `git diff --check` sạch.
- **Giới hạn phát hiện:** không chạy full suite toàn lab hoặc acceptance; chỉ xác nhận nhóm 141 test Jev/FAQ đã chọn. Không gọi Jev API live.
- **Review tự động:** từ chối xóa nguyên `tests/test_faq_hit.py` vì file chứa regression cho validator FAQ code hiện hành. Giữ kiểm tra validator, gỡ các ca routing Jev-selected cũ; flow mới được kiểm trong `test_exact_faq_routing.py`.
- **Bước tiếp theo:** chưa còn bước bắt buộc trong phần dọn Jev/FAQ legacy; không xóa test validator FAQ.

---
# Luồng Jev/FAQ theo leader — chia từng phần (2026-10-13)

- **Mục tiêu hiện tại:** Jev intent theo PL; FAQ grounded exact/alias do code kiểm chứng; giảm Jev call không cần thiết cho FAQ exact.
- **Việc đã hoàn thành:** Phần 1 tách confidence API khỏi probability từng intent. Phần 2 thêm precheck FAQ grounded exact/verified-alias an toàn trước Jev. Phần 3 audit regression toàn bộ; không sửa runtime vì lỗi full-suite tập trung ở test legacy đang đòi hợp đồng Jev FAQ đã bỏ hoặc hành vi ngoài phạm vi Jev/FAQ.
- **Kiểm chứng:** Jev + exact FAQ mục tiêu 15/15 đạt sau regression. Full unit: 568 tests, 60 failures + 12 errors. Acceptance: 62 tests, 39 failures. Một acceptance assertion yêu cầu Jev gọi cả khi exact FAQ hit, trái với flow cache-hit hiện hành; nhiều acceptance khác dùng `CompatibilityChatLab`/fixture cũ. Kết quả chi tiết ở `chat_cli_lab/description/04_jev_decision.md`. Full suite chưa đạt.
- **File đã sửa trong Phần 3:** chỉ nhật ký `chat_cli_lab/description/04_jev_decision.md` và status này; không sửa test/runtime diện rộng.
- **Quyết định quan trọng:** không đổi runtime để thỏa các test còn khẳng định Jev chọn FAQ, hoặc test pricing/tool/session không thuộc phần Jev/FAQ. Tách migration test legacy thành phần độc lập nếu cần xử lý tiếp.
- **Vấn đề còn lại:** full unit/acceptance chưa xanh; cần phân loại và cập nhật test legacy theo contract hiện hành ở phạm vi riêng. Chưa đo holdout/accuracy cho 14 intent. Mask/rule, amount-role, tool/verifier/HITL vẫn thuộc task khác.
- **Bước tiếp theo:** chưa còn bước bắt buộc trong phần dọn Jev/FAQ legacy; không xóa test validator FAQ.
---
# Chuẩn hóa file FAQ (2026-10-13, schema v2)

- **Mục tiêu hiện tại:** chuẩn hóa cấu trúc một FAQ mẫu và viết lại `chat_cli_lab/state/faq.json` theo schema gọn, giữ đủ dữ liệu phục vụ runtime.
- **Việc đã hoàn thành:** đổi JSON sang nhóm `key/question/intent/answer/validation/usage/aliases`; loader còn đọc schema cũ; exporter ghi schema v2. Với 302 mục đã xác minh `sources` trùng hoàn toàn với nguồn gộp trong `answer`, và 184 mục grounded có `conditions.schema_version` trùng `validation_version`; đã bỏ hai bản sao này cùng dòng note không phải dữ liệu. Giữ đủ 184 grounded + 118 review_only, answers, proof/source_records, scope, aliases, fingerprint, version, usage/TTL.
- **Việc đang làm:** chưa chạy test ứng dụng sau migration.
- **File đã sửa/tạo:** `chat_cli_lab/storage.py`, `chat_cli_lab/state/faq.json`, `chat_cli_lab/tests/test_context_data.py`, `chat_cli_lab/tests/test_faq_reuse.py`, `chat_cli_lab/description/04_jev_decision.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** chỉ loại dữ liệu dẫn xuất được chính xác; không loại FAQ review_only hay bằng chứng. File schema cũ vẫn được loader chấp nhận để hỗ trợ tương thích.
- **Lỗi/vấn đề còn tồn tại:** chưa xác minh bằng test restart/load thật sau migration; đã kiểm cấu trúc JSON và bất biến dữ liệu trong bước chuyển đổi.
- **Bước tiếp theo cần làm:** chạy test storage/load/reuse/exact FAQ và unit/acceptance liên quan theo yêu cầu kiểm thử; xác nhận API/provider vẫn chưa gọi.

# Phạm vi Jev và FAQ (ghi chú lịch sử trước quyết định intent-only, 2026-10-13)

- **Trạng thái tại thời điểm ghi chú:** bản nháp khi đó vẫn mô tả Jev FAQ semantic và chưa chạy test; quyết định người dùng sau đó bỏ nhánh này để theo flow intent-only.
- **Quyết định hiện hành:** xem phần Jev/FAQ ở đầu file và `spec/04_jev_decision.md`; không dùng các mô tả cũ dưới đây làm trạng thái runtime.

# chat_cli_lab — retrieval FAQ theo từ khóa/đồng nghĩa cho Jev (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** mở rộng đồng nghĩa cục bộ trước khi lọc đủ nhóm khái niệm; gửi mọi ứng viên phù hợp từ FAQ active cho Jev.
- **Việc đã hoàn thành:** source review có 300 mục tương ứng trong FAQ active; active JSON có thêm 2 mục. `FAQStore.candidates` xét canonical, alias và mô tả chứng cứ công khai gắn với FAQ; xử lý nhóm từ/cụm như giá–tiền, quãng đường–đi xa, nạp điện–sạc, trả góp. Jev nhận toàn bộ ứng viên không top-4. Duy trì `review_only` chỉ là ứng viên; validator vẫn chặn replay semantic chưa grounded. Thêm test đồng nghĩa, >4 mục, điều kiện giá/pin, và không quyết định FAQ hit bởi retrieval.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/storage.py`, `chat_cli_lab/providers.py`, `chat_cli_lab/tests/test_faq_candidates.py`, `chat_cli_lab/tests/test_faq_equivalence.py`, `chat_cli_lab/description/keyword_candidate_retrieval.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** bỏ từ đệm khỏi retrieval gate nhưng giữ nội dung truy vấn gốc cho Jev/validator; chứng cứ là tín hiệu tìm ứng viên, không tự cho phép dùng đáp án. Negative scope như “chưa/không gồm pin” vẫn tới Jev để được kiểm tra điều kiện.
- **Lỗi/vấn đề còn tồn tại:** đồng nghĩa là từ điển cục bộ có chủ đích, chưa bao phủ mọi cách diễn đạt; chưa chạy API live trong lượt này.
- **Bước tiếp theo cần làm:** người dùng có thể kiểm thử CLI hoặc yêu cầu bộ live evaluation riêng nếu muốn đo recall/false candidates trên Jev thật.

## Benchmark embedding — tạm dừng theo chỉ đạo mới

- Benchmark hai model chưa chạy. Runtime thiếu thư viện ML; lần cài CPU bị dừng sau khi ổ C giảm dung lượng đáng kể. Môi trường tạm do task tạo đã được dọn; không tải model weights và không có kết quả benchmark. Người dùng chuyển hướng sang retrieval từ khóa.

# Chỉnh CV theo comment bỏ CLI (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** xóa phần nhắc CLI trong mô tả dự án Xe X của CV Vinmec, đồng bộ PDF và Word.
- **Việc đã hoàn thành:** bỏ toàn bộ câu nói về standalone CLI/tích hợp tương lai; giữ mô tả đóng góp source-grounded responses/FAQ caching. Đã cập nhật Word/PDF, render và xem toàn trang; PDF còn một trang, không còn từ CLI, 17 kiểm tra nội dung đạt và 9 hyperlink khớp. DOCX 142701 bytes, PDF 118472 bytes.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** WORK_STATUS.md; cv_ai20k/vinmec/build_vinmec_cv.py, artifact.md, qa/verify_cv.py, qa/cv_content.txt, qa/pdf_text.txt, qa/verification.json, qa/cv-1.png; cập nhật output/Nguyen_Minh_Hien_Vinmec_Intern_CV.docx và .pdf trong thư mục artifact riêng.
- **Quyết định quan trọng:** chỉ bỏ câu nói về CLI/tích hợp tương lai; không thêm tuyên bố đã tích hợp vào ứng dụng chính.
- **Lỗi/vấn đề còn tồn tại:** không có lỗi nội dung/bố cục mới sau chỉnh sửa; dùng Word/Poppler như lượt trước.
- **Bước tiếp theo cần làm:** bàn giao hai bản đã cập nhật; không chỉnh các phần khác.

# CV theo giao diện cũ và định hướng Vinmec Hà Nội (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** chỉnh CV tiếng Anh theo bố cục CV cũ có cột xám/ảnh cá nhân, định hướng Data Science / Machine Learning Intern tại Vinmec Hà Nội; tư vấn các bước tăng độ phù hợp.
- **Việc đã hoàn thành:** người dùng xác nhận chưa có JD và chọn Hà Nội; đọc CV/nguồn cũ, trích xuất ảnh gốc, đo bố cục; dựng bản tiếng Anh một trang có cột xám, ảnh tròn, thanh tiêu đề tối và timeline dự án. Nhấn DeepWeeds, Forest CoverType, RAG evaluation, Xe X; giữ các dự án phần mềm ngắn. Chỉnh profile sang nguyện vọng thực tập Vinmec Hanoi, quan tâm dữ liệu y tế/phân tích ảnh y tế. Các số liệu ML giữ nguyên bằng chứng đã xác minh.
- **Việc đang làm:** không còn phần authoring/kiểm tra bắt buộc; bàn giao CV và khuyến nghị ứng tuyển.
- **File đã sửa/tạo:** WORK_STATUS.md; artifact dưới C:/Users/DELL/.codex/visualizations/2026/10/12/01a12f13-447e-7cf3-94e4-97d1651417a7/cv_ai20k/vinmec/: artifact.md, build_vinmec_cv.py, export_word.ps1, portrait.jpg, qa/*; hai bản cuối output/Nguyen_Minh_Hien_Vinmec_Intern_CV.docx và .pdf. Không đưa PII vào source repo.
- **Quyết định quan trọng:** giữ tiếng Anh/vị trí DS-ML theo lựa chọn trước; không biến coursework thành kinh nghiệm y tế, không đổi DeepWeeds thành dự án y tế. Chỉ thêm định hướng ứng tuyển; dự án healthcare mới là đề xuất chưa thực hiện.
- **Kết quả kiểm tra:** xuất DOCX bằng Microsoft Word ẩn, render PDF bằng Poppler và xem ảnh toàn trang; một trang A4 sạch, không tràn/cắt chữ, bounds x18.0-572.52pt y40.04-793.57pt. 17 kiểm tra nội dung đạt, DOCX ZIP hợp lệ, không tracked changes, 9 hyperlink nhúng khớp giữa DOCX/PDF. PDF 118683 bytes, DOCX 142749 bytes. Thay font Be Vietnam Pro bằng Arial, giữ kiến trúc bố cục mẫu.
- **Nguồn tuyển dụng/định hướng:** tìm được JD Applied AI/ML Engineer - Microbiome & Immunology tại Vinmec-VinUni Institute of Immunology (vinuni.talent.vn/job/applied-aiml-engineer-microbiome-immunology-vinmec-vinuni-institute-of-immunology-10994), trang hiển thị hạn 31/12/2026, toàn thời gian onsite Hà Nội; cần kinh nghiệm dữ liệu y sinh, Python, ML, RAG, chống leakage và prototype. Đây không phải vị trí intern. Đề xuất BloodMNIST/MedMNIST như dự án học/nghiên cứu, baseline + macro-F1/per-class recall/confusion matrix + phân tích lỗi + demo; chưa thực hiện và không đưa vào CV như thành tích.
- **Lỗi/vấn đề còn tồn tại:** chưa xác nhận được tin DS/ML Intern đang mở tại Vinmec Hà Nội. Không có LibreOffice nên dùng Word/Poppler để kiểm bản render thực tế. Web fetch các repo coursework trả cache miss; URL giữ theo config/CV cũ, chưa xác nhận truy cập công khai. Không gửi hồ sơ hoặc liên hệ HR thay người dùng.
- **Bước tiếp theo cần làm:** không còn bước bắt buộc cho yêu cầu chỉnh CV/tư vấn này. Trước khi ứng tuyển, người dùng nên mở thử Code links bằng cửa sổ ẩn danh, chuẩn bị giải thích pipeline/split/macro-F1 và hỏi đầu mối AI20K về cơ hội thực tập tại Vinmec hoặc nhóm nghiên cứu Vinmec-VinUni.

# CV AI20K cho thực tập Data Science Machine Learning (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** viết CV tiếng Anh từ CV cũ và track4.rar/lev3.rar; ưu tiên Data Scientist / Machine Learning Intern. Người dùng xác nhận chưa có thông tin mới ngoài tài liệu.
- **Việc đã hoàn thành:** đọc CV PDF cũ, kiểm tra ảnh trang đầu, giải nén hai archive vào vùng artifact riêng; đọc các chủ đề AI20K và tìm bài làm cục bộ để kiểm chứng thành tích. Đã xác định dữ liệu thực nghiệm DeepWeeds, Neural Network, AI Evaluation và mã P-148.
- **Việc đang làm:** không còn; đã soạn và kiểm tra CV tiếng Anh một trang, ưu tiên Data Science / Machine Learning Intern.
- **File đã sửa/tạo:** WORK_STATUS.md; artifact tạm/nguồn giải nén nằm dưới C:/Users/DELL/.codex/visualizations/2026/10/12/01a12f13-447e-7cf3-94e4-97d1651417a7/cv_ai20k/. Không đưa thông tin cá nhân vào repo.
- **Quyết định quan trọng:** mô tả bài học như coursework, chỉ ghi kết quả có artifact; các dự án cũ ghi là projects, không tự thêm doanh nghiệp/kinh nghiệm làm thuê. Không đổi mốc học vấn trong CV cũ hoặc tự nhận đã tốt nghiệp/chứng chỉ AI20K. CLI P-148 hiện riêng và sẽ tích hợp sau theo người dùng.
- **Kết quả:** hai bản cuối ở cv_ai20k/output/Nguyen_Minh_Hien_Data_Science_ML_Intern_CV.docx và .pdf trong vùng artifact nêu trên. Chọn DeepWeeds, Forest CoverType, RAG Evaluation, P-148; giữ Commuin Social và Tech Store ngắn ở cuối. Đối chiếu số liệu với báo cáo/JSON/XLSX thật; thông tin học vấn/liên hệ giữ theo CV cũ.
- **Lỗi/vấn đề còn tồn tại:** không còn lỗi artifact sau kiểm tra. LibreOffice không có nên đã xuất PDF bằng Microsoft Word ẩn; đọc lại PDF, render Poppler và xem ảnh xác nhận một trang sạch, văn bản đủ, 8 liên kết. Chưa kiểm tra khả năng truy cập công khai các repo; URL lấy từ config Git cục bộ/CV cũ. Không tự thêm GPA, chứng chỉ, trình độ tiếng Anh hoặc doanh nghiệp.
- **Bước tiếp theo cần làm:** bàn giao PDF và Word để người dùng sử dụng/chỉnh sửa; không sửa runtime hoặc tiếp tục tác vụ live lịch sử. Nguồn và kiểm tra chi tiết lưu riêng ở cv_ai20k/qa/evidence_notes.md.

# Quét dự án — mô tả và kỹ thuật sử dụng (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** quét P-148 và viết ngắn gọn phần mô tả dự án/công nghệ theo yêu cầu người dùng.
- **Việc đã hoàn thành:** đọc trạng thái, README gốc/frontend/CLI, dependency manifests, Docker/CI, API/model/tool và luồng chat CLI; đối chiếu tài liệu với file thực tế.
- **Việc đang làm:** không còn trong yêu cầu mô tả này; các nhiệm vụ lịch sử bên dưới giữ nguyên trạng thái riêng.
- **File đã sửa/tạo:** chỉ cập nhật WORK_STATUS.md; phần mô tả được trả trực tiếp trong chat.
- **Quyết định quan trọng:** mô tả Xe X là trợ lý tư vấn xe máy điện VinFast; nêu Next.js/React/TypeScript, Python/FastAPI/Pydantic, SQLAlchemy/PostgreSQL, FAQ/Jev/LLM, truy xuất Data v4 có nguồn, kiểm chứng câu trả lời, Docker/GitHub Actions. Không coi LangGraph/ChromaDB trong sơ đồ template là runtime đang có.
- **Định hướng người dùng xác nhận:** phần chat CLI sẽ được tích hợp vào mã nguồn chính trong tương lai; mô tả đây là phần lõi AI đang phát triển để tích hợp. Chưa thực hiện tích hợp trong yêu cầu mô tả này.
- **Lỗi/vấn đề còn tồn tại:** checkout hiện không có src/agent và src/services dù API còn import các module này; không xác nhận backend web chạy được. CLI là luồng riêng và main.py đang tắt Tool18 ở live. Không chạy ứng dụng, test hoặc API vì yêu cầu chỉ quét và mô tả.
- **Bước tiếp theo cần làm:** không còn bước bắt buộc cho yêu cầu này; không sửa code hoặc tiếp tục tác vụ live lịch sử.

# chat_cli_lab — rà logic, sửa lỗi và kiểm thử toàn luồng (2026-10-12, hoàn tất trong phạm vi kiểm)

- **Mục tiêu hiện tại:** đọc code/spec, kiểm từng phần, sửa lỗi có bằng chứng, test lại toàn bộ và live đến khi không còn lỗi tìm thấy trong bộ kiểm đã chạy.
- **Việc đã hoàn thành:** đọc/đối chiếu từng phần, baseline 533/533 + acceptance 62/62; thêm 19 regression methods có subtests. Sửa social/provider validation, source scope trước direct/FAQ, cache metadata/proof/dedup, PII có định dạng, price list giữ đúng tập xe, “tối đa” nhầm “tôi”, numeric sign, legacy inventory và comparison thiếu xe. Có log red/fix/retest thật; cập nhật README/LOGIC và 12 nhật ký theo phần.
- **Kiểm chứng cuối cục bộ:** kiểm riêng 39 module đạt 552/552, full cuối 552/552 (31.946s), acceptance cuối 62/62 (0.365s); compile 110 file đạt, diff-check đạt. 19 regression methods; chưa thay code runtime sau lượt full v3 này. CLI subprocess smoke 3/3.
- **Kiểm live cuối:** `logic_audit_live_final_clean_20261012T072923Z` đủ 33 cases/43 turns, 2 provider failures (fast_missing source URLError, fast_typo Jev ProviderError), 41 turns không lỗi automated. Chạy lại đúng 2 ca ở `logic_audit_live_network_recheck_20261012T073732Z`: 2/2 đạt, 2 Jev + 6 writer calls thành công, 0 provider failure. Đã rà câu trả lời/ngữ cảnh; không gộp retry thành batch 43/43 sạch lỗi. FAQ repeat lượt2/3 hit với 0 model calls. Data/.env/FAQ/social JSON không đổi.
- **Việc đang làm:** không còn trong audit hiện tại.
- **File đã sửa/tạo:** `WORK_STATUS.md`; trong `chat_cli_lab/`: `providers.py`, `logic.py`, `source_answers.py`, `json_data.py`, `verified_cache.py`, `faq_hit.py`, `faq_equivalence.py`, `parse.py`, `tool_answers.py`, `natural_writer.py`, `legacy_faq.py`, `tests/test_audit_regressions.py`, `tests/run_live_logic_audit.py`, README, LOGIC_AND_JEV; nhật ký `description/audit_logic_20261012.md`, 12 nhật ký theo phần và log baseline/regression/module/full/acceptance/live cùng thư mục.
- **Quyết định quan trọng:** yêu cầu hiện tại kiểm toàn bộ thay cho giới hạn bàn giao từng phần cũ; vẫn kiểm/test/tự phản biện từng nhóm. Giữ CLI live tắt Tool18 như code hiện tại. Data v4, .env, FAQ bền vững chỉ đọc; live dùng câu tổng hợp, dữ liệu public và store tách biệt, không nạp session cá nhân. Không branch/commit/push.
- **Lỗi/vấn đề còn tồn tại:** không còn failure/error cục bộ hoặc lỗi logic mới trong các ca đã rà. API có lỗi rải rác ở batch đầy đủ, recheck cuối đạt. Writer rejected trả source fallback đúng thiết kế. Chưa chứng minh mọi lời làm rõ đều hữu ích/mọi câu model đều đúng; Tool18 live vẫn tắt theo cấu hình đã có.
- **Bước tiếp theo cần làm:** không còn kiểm bắt buộc trong phạm vi audit này. Khởi động CLI process mới để dùng code sửa. Không commit/push; branch NguyenMinhHien, HEAD 98c6a9f46f999f8de39b37c00efd324e5e2aef22. Báo cáo và artifacts: `chat_cli_lab/description/audit_logic_20261012.md`.

# chat_cli_lab — kiểm tra câu xã giao kèm yêu cầu xe (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** xác nhận câu có alias xã giao nhưng kèm câu hỏi về xe vẫn vào luồng tra cứu xe.
- **Việc đã hoàn thành:** kiểm tra 3 câu gồm câu chào thường, alias “Chào shop, mình ghé hỏi chút” + giá Evo, và alias “Rất vui được gặp bạn” + giá Evo. Cả 3 đều vào `source_lookup`; social Jev không bị gọi; source planner/writer nhận câu hỏi.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/tests/test_social_faq.py`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** câu có nội dung xe không được trả lời từ alias xã giao; social probe bị bỏ qua và request đi tới xử lý nguồn.
- **Kiểm chứng:** test riêng `chat_cli_lab.tests.test_social_faq` đạt 9/9; `git diff --check` đạt.
- **Lỗi/vấn đề còn tồn tại:** đây là test tích hợp cục bộ dùng writer/provider giả để xác nhận định tuyến, không phát sinh API live hoặc câu trả lời thật.
- **Bước tiếp theo cần làm:** không còn.

## Bổ sung alias FAQ xã giao theo live test (2026-10-12)

- Thêm “Chào shop, mình ghé hỏi chút” vào `greeting_question_preface`; thêm “Rất vui được gặp bạn” vào `greeting_new_customer`.
- Test alias exact đạt trong bộ test xã giao; dữ liệu JSON hợp lệ và không trùng sau chuẩn hóa.

## Kết quả kiểm thử live FAQ xã giao (2026-10-12)

- **Mục tiêu hiện tại:** test câu xã giao khớp exact/alias và paraphrase mới qua Jev live; xác nhận câu có nội dung xe không bị giữ ở social FAQ.
- **Việc đã hoàn thành:** exact/alias đạt 94/94. Gọi Jev trực tiếp với 20 câu tổng hợp và context rỗng: 12 chọn FAQ, 2 social miss bị từ chối, 6 chuyển luồng thường (gồm mixed vehicle, câu xe, một câu hỗ trợ tra cứu và câu uncertain). Mọi ca provider thành công; không gọi Vilao/AI writer. Tổng usage Jev báo 50.382 input tokens, 2.742 output tokens, USD 0.002116044.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/tests/run_live_social_faq.py`; `chat_cli_lab/description/live_social_faq_20261012.jsonl`, `.summary.json`; cập nhật `chat_cli_lab/description/social_faq.md`.
- **Quyết định quan trọng:** chỉ gửi câu tổng hợp, FAQ xã giao công khai và context rỗng tới `openrouter.ai`; không gửi session, không gọi Vilao/writer. Log lưu route/usage, không lưu raw provider response hoặc bí mật.
- **Lỗi/vấn đề còn tồn tại:** Jev không chọn mục cho “Chào shop, mình ghé hỏi chút” và “Rất vui được gặp bạn” dù nhận diện là social; chúng sẽ bị từ chối theo chính sách hiện tại. “Bạn có thể giúp mình tra cứu không?” được phân loại `not_social`, nên đi luồng thường.
- **Bước tiếp theo cần làm:** xem hai ca social miss và quyết định có bổ sung alias; chưa sửa FAQ/code trong lượt test này.

## chat_cli_lab — tạo bộ FAQ xã giao và route riêng (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** dùng file câu xã giao riêng; canonical/alias exact trả ngay, câu chưa khớp được Jev phân loại/chọn, Jev không thấy câu trả lời thì từ chối, không gọi AI writer.
- **Việc đã hoàn thành:** đọc file nguồn 315 câu/10 nhóm; lọc thành 9 câu chuẩn + 85 alias từ chủ đề giao tiếp thuần túy; thêm lookup chuẩn hóa, Jev social decision, trả lời exact/selected, từ chối social miss, giữ câu chào kèm yêu cầu xe ở luồng vehicle.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/social_faq.json`, `social_faq.py`, `logic.py`, `providers.py`, `main.py`, `tests/test_social_faq.py`, `description/social_faq.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** câu bảo hành/trạm sạc/so sánh/showroom/thông tin xe và các feedback có thể gắn với câu trả lời không vào bộ đường tắt xã giao. Không gọi API live trong lượt này.
- **Kiểm chứng cuối:** py_compile đạt; test riêng 8/8; full suite 532/532; CLI offline smoke exact alias trả đúng route, không gọi Jev/writer; JSON 9 entries/85 aliases; `git diff --check` đạt. Không gọi API live.
- **Lỗi/vấn đề còn tồn tại:** chưa kiểm schema mới với Jev API live. Jev có thể phân loại sai trên câu diễn đạt mới; miss thuộc social bị từ chối, còn câu Jev xếp `not_social` trở lại luồng bình thường.
- **Bước tiếp theo:** chưa còn bước bắt buộc trong phần dọn Jev/FAQ legacy; không xóa test validator FAQ.

## chat_cli_lab — tạm tắt thực thi Tool 18 trong CLI live (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** để AI xử lý câu hỏi so sánh/chi phí/trả góp bằng source selection và grounded writer; tạm thời không gọi executor Tool 18 trong CLI live.
- **Việc đã hoàn thành:** thêm `tools_enabled` gate; main truyền false ở live; bỏ contract/input refs và chỉ dẫn gọi tool khỏi AI request; chặn tool request còn sót; tiếp tục source selection và writer; ghi trace tắt tool/số request bị bỏ qua.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/main.py`, `logic.py`, `providers.py`, `source_context.py`, `tests/test_source_context.py`, `tests/test_tool_answers.py`; log `chat_cli_lab/description/live_tool_execution_disabled_trial.md`; cập nhật file này.
- **Quyết định quan trọng:** giữ code và test Tool 18 để có thể bật lại sau; chỉ CLI live mặc định tắt tool, offline không đổi. AI phải dựa vào chứng cứ P-148 và nêu thiếu dữ liệu nếu không có kết quả tính; không được tự tạo số.
- **Kiểm chứng:** py_compile đạt; source_context 17/17; tool_answers 40/40; toàn tests 524/524; acceptance offline 62/62; diff-check đạt. Không gọi API live, không sửa FAQ/Data v4/.env.
- **Lỗi/vấn đề còn tồn tại:** câu cần phép tính có thể chỉ nhận thông tin liên quan hoặc báo chưa đủ dữ liệu khi catalog/tài liệu không có sẵn kết quả tính. Các test này chứng minh routing/suppression cục bộ, chưa chứng minh live model tuân thủ prompt.
- **Bước tiếp theo cần làm:** thoát và chạy lại CLI live để nạp code. Khi yêu cầu tích hợp tool, bật flag tại `main.py`, phục hồi chỉ dẫn tool planner, rồi retest nhóm công cụ.

## chat_cli_lab — lượt kiểm tra 100 câu live sau tối ưu context (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** chạy lại bộ 100 câu tổng hợp lượt 2 trên code sau tối ưu context; ghi từng câu, đường Jev/Vilao/tool, token và vấn đề.
- **Việc đã hoàn thành:** chạy live đủ 100/100 câu trên 25 chủ đề. Jev 100/100 thành công; Vilao 192/192 method calls thành công; không provider/runtime exception. Ghi JSONL đầy đủ và issues JSONL riêng. Hai yêu cầu catalog-wide gọi `compare_vehicles` với `vehicle_ids: []` rồi trả `no_evidence` (Q264 xếp tốc độ, Q258 so dung tích cốp) — đây là lỗi thực thi có bằng chứng. Ba câu có thể bị Jev từ chối nhầm: hỏi chính sách lưu dữ liệu cá nhân (2) và tính chi phí điện (1). Có 18 route `none`, 15 `related_only`, 14 writer proposal bị từ chối; đây là danh sách cần rà câu/nguồn, không mặc định toàn bộ sai. 52 request Vilao vượt 30.000 prompt token, cao nhất 161.091. So lượt 2 cũ, AI prompt token giảm 7.4%; cost provider báo cùng mức USD 0.01309988. Tổng thời gian trong 100 lần xử lý câu 1034.39 giây.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/tests/run_live_faq_miss_100_round2.py`; `chat_cli_lab/description/live_faq_miss_100_round2_20261012T033519Z.jsonl`, `.issues.jsonl`, `.summary.json`, `_summary.md`; `WORK_STATUS.md`.
- **Quyết định quan trọng:** dùng lại chính xác batch 100 câu lượt 2 để so sánh; lượt bị ngắt sau 31 câu nên thêm resume, nối từ câu 32 và giữ nguyên 31 dòng đã có. Các log chứa câu tổng hợp, preview câu trả lời và usage; không lưu raw provider response, FAQ persistent không sửa, không nạp session history. Nhãn expected route là chỉ dấu review, không phải gold label. Tool `needs_info` là thiếu đầu vào cần hỏi, không tính lỗi thực thi.
- **Kiểm chứng:** preflight 100 câu/25 topic, không trùng canonical/alias FAQ và wording lượt 1; `py_compile` đạt; log cuối có 100 ID duy nhất; mọi call Jev/Vilao thành công. So với log cũ: FAQ hit 43→43, tool answer 9→9, none 19→18, related-only 9→15, source lookup 12→9, out-of-scope 8→6; AI prompt token 5,059,957→4,686,199 (-7.4%).
- **Lỗi/vấn đề còn tồn tại:** ngoài hai lần tool compare với danh sách xe rỗng, còn các ca cần review chất lượng nêu trong summary; 52 request vẫn có planner context lớn. Chỉ số cost lấy từ provider, không phải hóa đơn đã đối soát. Bộ câu từ ngân hàng tổng hợp 300 mục, không phải holdout độc lập.
- **Bước tiếp theo cần làm:** xử lý catalog-wide compare để executor tự lấy ID xe phù hợp hoặc hỏi làm rõ, rồi test riêng hai trường hợp tốc độ tối đa/dung tích cốp; xem 3 ca out-of-scope và các ca related-only/no-evidence trong issues JSONL.
## chat_cli_lab — lượt 2: 100 câu live khác lượt trước (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** chạy 100 câu tổng hợp khác lượt trước, không trùng FAQ canonical/alias, phủ chủ đề và ghi route/calls/usage.
- **Việc đã hoàn thành:** preflight 100 câu, 25/25 topic; không trùng canonical/alias FAQ và không trùng nguyên văn lượt 1. 62 câu chọn từ item ngân hàng chưa chạy trước; chủ đề ít item tái dùng intent nhưng dùng cách hỏi mới. Live hoàn tất 100/100; JSONL có 100 ID/câu duy nhất; Jev 100/100 thành công, Vilao 194/194 method calls thành công; provider failures 0, lỗi ca 0. Luồng: Jev→AI 54, chỉ Jev 46. Route: FAQ hit 43, source lookup 12, tool answer 9, related-only 9, none 19, out_of_scope 8. Token: Jev input/output 311902/9832; AI prompt/completion 5059957/25558; cost provider báo USD 0.01309988; 877.11 giây.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/tests/run_live_faq_miss_100_round2.py`; `chat_cli_lab/description/live_faq_miss_100_round2_20261012T023731Z.jsonl`, `.summary.json`, `_summary.md`; `WORK_STATUS.md`.
- **Quyết định quan trọng:** câu tổng hợp/public, API Jev/Vilao theo quyền live đã có; FAQ persistent chỉ đọc, từng ca dùng store RAM, không nạp lịch sử; raw provider response và bí mật không lưu.
- **Lỗi/vấn đề còn tồn tại:** bộ câu là paraphrase/item từ ngân hàng tổng hợp 300 câu, không phải 100 intent độc lập hoặc holdout; số tiền là usage cost do provider báo.
- **Bước tiếp theo cần làm:** xem summary và từng dòng JSONL; không sửa code production trong lượt benchmark này.
## chat_cli_lab — xác định AttributeError trong lượt 100 câu live (2026-10-12, đã xác định)

- **Mục tiêu hiện tại:** phân biệt lỗi runtime CLI với lỗi logger của 9 dòng `AttributeError`.
- **Việc đã hoàn thành:** traceback tái hiện `AttributeError: 'list' object has no attribute 'get'` trong `tests/run_live_500_routes.py` khi logger đọc `evidence_review.assessment`; `ChatLab.answer` đã trả về trước đó. Sửa hai vị trí xử lý review dạng dict/list và thêm `assess_tools` vào bộ đếm. Recheck đúng 9 câu đạt 9/9 xử lý, không runtime/logger error; 8 route `tool_answer`, 1 route `none`; cả 9 đi Jev→AI.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** sửa `chat_cli_lab/tests/run_live_500_routes.py`; tạo `chat_cli_lab/tests/diagnose_live_attributeerror.py`, `recheck_live_attributeerror_cases.py`; log traceback `chat_cli_lab/description/live_attributeerror_trace*.jsonl`, log recheck `live_faq_miss_100_all_topics_recheck9_v3.jsonl`; cập nhật summary 100 câu và file này. Runtime CLI và FAQ thật không sửa.
- **Quyết định quan trọng:** 9 lỗi ban đầu phân loại lại là lỗi logger sau khi `ChatLab.answer` hoàn tất. Bộ đếm live cũ cũng bỏ sót `assess_tools`, nên 181 Vilao calls và USD 0.01339750 của lượt đầu là số thấp hơn thực tế; không gộp với chi phí recheck.
- **Lỗi/vấn đề còn tồn tại:** route của 9 ca gốc không được lưu trước khi logger sập; recheck quan sát 8 `tool_answer`, 1 `none`, nhưng đây là lượt chạy lại.
- **Bước tiếp theo cần làm:** xem traceback mẫu và log recheck9; nếu cần tổng call/cost chính xác cho 100 câu trong cùng lượt, chạy lại bộ 100 với logger đã sửa.

## chat_cli_lab — 100 câu FAQ miss live phủ tất cả topic (2026-10-12, hoàn tất có giới hạn)

- **Mục tiêu hiện tại:** chạy 100 câu chưa trùng canonical/alias qua API live, ghi rõ câu chỉ qua Jev hay Jev rồi AI.
- **Việc đã hoàn thành:** FAQ có 302 mục và chứa canonical/alias cho toàn bộ 300 câu trong question bank; tạo 100 paraphrase mới, kiểm tra exact miss trước từng request, phủ 25/25 topic. Live hoàn tất 100/100. 9 lỗi ban đầu là logger, không phải runtime; recheck cả 9: 8 `tool_answer`, 1 `none`, không lỗi. Bộ đếm lượt đầu bỏ `assess_tools`, nên số Vilao 181 calls/cost chưa đầy đủ. Luồng ban đầu: Jev→AI 55, chỉ Jev 45 theo các dòng logger thành công; 9 recheck đều Jev→AI.
- **Việc đang làm:** không còn trong lượt này.
- **File đã sửa/tạo:** `chat_cli_lab/tests/run_live_faq_miss_100_all_topics.py`; `chat_cli_lab/description/live_faq_miss_100_all_topics_20261012T020324Z.jsonl`, `.summary.json`, `_summary.md`; `WORK_STATUS.md`.
- **Quyết định quan trọng:** câu là paraphrase tổng hợp từ bộ 300 câu, không khẳng định 100 intent mới. FAQ bền vững read-only, store RAM mới cho từng ca, không nạp lịch sử chat. Live chỉ gửi câu hỏi tổng hợp và dữ liệu catalog công khai.
- **Đính chính:** 9/100 `AttributeError` là lỗi trong harness `summarize()` do `.get()` trên `assessment` dạng list; recheck 9/9 `ChatLab.answer` không lỗi (8 `tool_answer`, 1 `none`). Bộ đếm lượt đầu bỏ sót `assess_tools`, nên 181 Vilao calls và USD 0.01339750 là thiếu. Xem investigation hiện tại ở đầu file và `live_faq_miss_100_all_topics_20261012T020324Z_summary.md`.
- **Bước tiếp theo cần làm:** nếu cần call/cost chính xác cho cả 100 câu trong cùng một lượt, chạy lại toàn bộ harness đã sửa; không gộp cost từ lần recheck9 vào số liệu lần đầu.

# WORK_STATUS

## chat_cli_lab — sửa mục 4: gate/trace/trùng FAQ (2026-10-12, hoàn tất có giới hạn)

- **Mục tiêu hiện tại:** Jev chọn FAQ hợp lệ trả ngay; giữ raw decision/lý do bị loại; ngăn FAQ trùng khi canonical/nguồn/phạm vi có proof. Dừng sau mục4.
- **Việc đã hoàn thành:** sửa default/includes price scope khi lookup cùng fact; không cho replay vượt low confidence/relevance guard. faq_gate giữ raw decision, suppression pending/revision, exact/replay/validation; provider faq_selection giữ confidence/threshold. Exact/alias replay0model; row exact xung đột không chọn tùy tiện. Writer canonical proof+source plan/records valid và scope phù hợp dùng key cũ+alias; JSON restart đã kiểm. Alias usage cập nhật nhưng không ghi im lặng thành hài lòng.
- **Việc đang làm:** không còn trong lượt này.
- **File đã sửa/tạo:** chat_cli_lab/faq_exact.py, faq_equivalence.py, verified_cache.py, storage.py, logic.py, providers.py, tests/test_faq_gate_trace.py, tests/test_exact_faq_routing.py, tests/run_live_faq_gate_trace.py; README.md, LOGIC_AND_JEV.md, PLAN_FAQ_GATE_AI.md; description/17_faq_gate_trace.md, description/17_cleanup_and_docs.md, description/live_faq_gate_trace.jsonl/summary.json, description/faq_gate_trace_checks/*; WORK_STATUS.md.
- **Quyết định quan trọng:** ngưỡng Jev giữ nguyên; không gộp chỉ vì cùng xe/giá, không gộp tool/related-only/expired/disputed/đổi nguồn hoặc canonical null. Không migration xóa FAQ thật; không sửa Data/.env/FAQ thật để test. Fixture public được seed controlled, followup API live với câu tổng hợp tại hai đích đã cho phép, mỗi ca RAM riêng.
- **Kiểm chứng:** baseline equivalence24/24,natural31/31; regression đầu2failures/3errors; cuối17/17 riêng,519/519 chung,62/62acceptance,0failure/error/skip. Live8ca:2exact/alias0call,1Jev accepted0.90→FAQ0Vilao;0.78dưới0.80→1AIreview; khác pin/xe/multi điAI;OOSdừngJev. TổngJev6/Vilao10,source_error0. py_compile/diff check đạt.
- **Lỗi/vấn đề còn tồn tại:** Jev có thể chọn sai nghĩa; không bảo đảm mọi paraphrase. Canonical null/khác wording chưa đủ để tự gộp. Dedup/proof/JSON restart kiểm controlled, không phải đo semantic live. Các giới hạn trước: parser “8% một năm” chưa thành typed annual interest ref; mở rộng source có thể tốn thêm token/call; writer có thể bị từ chối.
- **Bước tiếp theo cần làm:** bốn mục đã bàn giao, xem description/17_faq_gate_trace.md và log từng mục. Dừng chờ yêu cầu mới; lỗi parser lãi suất là phạm vi riêng còn mở.
## chat_cli_lab — sửa mục 3: giảm context chứng cứ (2026-10-12, hoàn tất có giới hạn)

- **Mục tiêu hiện tại:** giảm payload planner, giữ nguồn cho paraphrase/đổi điều kiện/nhiều ý và fallback; chỉ mục 3 rồi dừng.
- **Việc đã hoàn thành:** pool442 (catalog212/document230); catalog đầy đủ + nguyên văn tài liệu chung/xe đã xác định + mục lục phần còn lại. AI read_ids mở nguyên văn; thiếu/uncertain/tool invalid mở full; unresolved mở full ngay. Bảng columns/rows lossless; giữ feedback lần đầu/trace usage từng stage. Test cuối15/15 riêng,502/502 chung,62/62acceptance;0failure/error/skip. py_compile/diff check đạt. Live7cặp cuối dùng PAY-07 từ kiểm lại tool: input545045→488365(-10.4%); Vilao20→22calls;7compact không source_error. Giữ log vòng đầu/vòng cuối/kiểm lại riêng.
- **Việc đang làm:** không còn trong lượt này; dừng mục3.
- **File đã sửa/tạo:** chat_cli_lab/source_context.py, logic.py, providers.py, tests/test_source_context.py, tests/run_live_source_context.py, tests/test_source_answers.py, tests/test_vehicle_context.py, README.md, LOGIC_AND_JEV.md, PLAN_FAQ_GATE_AI.md, description/17_source_context.md, description/17_cleanup_and_docs.md, description/live_source_context*.jsonl/summary.json, description/source_context_checks/*; WORK_STATUS.md.
- **Quyết định quan trọng:** không lọc lexical hoặc dùng preview làm fact; nguồn/số/điều kiện giữ nguyên; tối đa2expansions và source recovery mục2 riêng. Baseline full/compact cùng model/prompt hiện hành, câu tổng hợp/public payload/API đã được phép, RAM FAQ. Không sửa Data/.env/FAQ thật hoặc gate mục4.
- **Lỗi/vấn đề còn tồn tại:** câu đơn giảm~38% nhưng multi/tool fallback tốn~46–48% hơn full; average bộ nhỏ giảm10.4%, không bảo đảm mọi câu nhanh/rẻ hơn. PAY-07 raw “8% một năm” chưa được parser thành annual interest ref; compact gọi tool hợp lệ và báo thiếu input, chưa sửa parser. Model có thể chọn thừa đoạn có nguồn hoặc đánh giá coverage sai; không phải holdout độc lập.
- **Bước tiếp theo cần làm:** mục4 gate/trace/trùng FAQ khi được yêu cầu; xem chat_cli_lab/description/17_source_context.md. Lỗi cách đọc lãi suất là vấn đề riêng còn mở.
## chat_cli_lab — sửa mục 2: phục hồi kế hoạch chứng cứ (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** xử lý ID trùng/lạ và status không có chứng cứ, ghi nguyên nhân; chỉ mục 2 rồi dừng.
- **Việc đã hoàn thành:** baseline source 14/14; regression đầu tái hiện 5 failures. Dedup ID có thật, tối đa một lượt AI sửa, validator kiểm lại, trace giữ lỗi/IDs/usage. Nếu retry vẫn kế hoạch rỗng hợp lệ thì none, không bịa/chọn xe thay thế/FAQ. Test cuối 10/10 riêng, 487/487 chung, 62/62 acceptance; 0 failures/errors/skips. Live cuối 3/3 không source_error, writer applied 3/3; Jev 3/Vilao 7 calls.
- **Việc đang làm:** không còn trong lượt này; dừng ở mục 2.
- **File đã sửa/tạo:** chat_cli_lab/source_recovery.py, source_answers.py, logic.py, providers.py, tests/test_source_recovery.py, tests/run_live_source_recovery.py, tests/test_vehicle_context.py, tests/test_tool_answers.py; description/17_source_recovery.md, description/17_cleanup_and_docs.md, description/live_source_recovery.jsonl, description/live_source_recovery_final.jsonl, description/source_recovery_checks/*; WORK_STATUS.md.
- **Quyết định quan trọng:** không đoán ID hay âm thầm bỏ ID lạ; không lặp feedback/đổi tool plan. Câu tổng hợp/public catalog; lỗi đầu chèn controlled, repair/writer/Jev live tại hai API đã cho phép; FAQ RAM, không sửa FAQ thật/Data/.env. Giữ output lỗi trước tự rà, không thay acceptance để đạt.
- **Lỗi/vấn đề còn tồn tại:** retry vẫn có thể lỗi và tốn thêm một planner call; malformed JSON/network ngay call đầu giữ đường lỗi. Payload retry khoảng 75k input tokens chưa giảm. Live chỉ ba ca có lỗi đầu controlled, không chứng minh mọi lỗi thật.
- **Bước tiếp theo cần làm:** mục 3 giảm evidence payload với kiểm coverage; sau đó mục 4 gate/trace/trùng FAQ. Xem chat_cli_lab/description/17_source_recovery.md; chờ yêu cầu tiếp tục.
## chat_cli_lab — sửa mục 1: đồng bộ ngữ cảnh xe (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** giữ xe người dùng nêu dù bước AI lỗi; thống nhất phạm vi câu nối cho FAQ/Jev/planner/tool/writer; chỉ sửa mục 1 rồi dừng.
- **Việc đã hoàn thành:** giữ tên xe trước provider; câu nối có raw/resolved question; đổi xe, toàn catalog và xe chưa biết không dùng nhầm phạm vi cũ; cache không lưu alias bare “giá”; JSON phiên ghi context. Baseline 14/14 và 31/31; regression đầu 7 test đỏ 2 failures/1 error. Test cuối riêng 15/15, suite 477/477, acceptance 62/62. Live scope 4/4, writer 3/3 đáp án có chứng cứ; Jev 4/Vilao 12 calls.
- **Việc đang làm:** không còn trong lượt này; dừng sau mục 1.
- **File đã sửa/tạo:** chat_cli_lab/turn_context.py, logic.py, tool_answers.py, providers.py, tests/test_vehicle_context.py, tests/run_live_vehicle_context.py, description/17_vehicle_context.md, description/17_cleanup_and_docs.md, description/live_vehicle_context.md/jsonl, description/vehicle_context_checks/*; WORK_STATUS.md.
- **Quyết định quan trọng:** raw question giữ nguyên cho Jev/source planner, phạm vi phiên đồng bộ qua resolved question; không tạo alias mơ hồ. Live dùng câu tổng hợp/public catalog/FAQ RAM; mở đầu lỗi có kiểm soát, câu nối gọi API thật. Không sửa dữ liệu/FAQ thật hoặc triển khai mục 2–4.
- **Lỗi/vấn đề còn tồn tại:** CTX-04 không dùng Evo thay Honda nhưng source selection còn “answer without evidence”; grammar tham chiếu hữu hạn. Lỗi ID chứng cứ, payload khoảng 75k token và gate FAQ/trùng FAQ vẫn chưa xử lý.
- **Bước tiếp theo cần làm:** mục 2 phục hồi lỗi chọn chứng cứ; xem chat_cli_lab/description/17_vehicle_context.md và log live/test cuối. Chờ yêu cầu tiếp tục từng mục.
## chat_cli_lab — phân tích log FAQ/Jev người dùng gửi (2026-10-12, chỉ phân tích)

- **Mục tiêu hiện tại:** giải thích FAQ hit vẫn gọi AI và source planner khoảng 74.000 input tokens trong log đính kèm.
- **Việc đã hoàn thành:** đọc log và đối chiếu code hiện tại. Bốn lượt gọi Vilao lần lượt 1/4/1/4; Jev confidence chọn FAQ ở lượt 2/3/4 là 0.76/0.31/0.35, khác với probability và có thể bị ngưỡng 0.8 loại. Source planner gửi toàn evidence_pool. Lượt hỏi giá thứ hai tạo FAQ thêm (eligible182→183), có hai key cho cùng ý giá Evo.
- **Việc đang làm:** không còn; trả lời phân tích.
- **File đã sửa/tạo:** chỉ WORK_STATUS.md; không sửa runtime, FAQ hoặc chạy API/test.
- **Quyết định quan trọng:** không hạ threshold hay sửa pipeline trong lượt chỉ phân tích. FAQ hit chỉ là route cuối, có thể xảy ra sau AI equivalence.
- **Log bổ sung:** câu “tôi muốn mua xe evo” lỗi `unknown/duplicate evidence identity`, validator loại toàn selection rồi dùng thông báo lỗi; chưa giữ selected_ids bị từ chối nên không biết chính xác ID lạ/trùng/quá20 hay sai kiểu. Câu nối “giá” được planner chọn đúng chứng cứ Evo, nhưng writer bị chặn `canonical changed vehicle or numeric scope`; tool_input_refs lại không có entity, cho thấy cần kiểm sự thống nhất scope phiên giữa planner và validator. Prompt planner 75.334 tokens. Không sửa code/API/FAQ trong lượt phân tích.
- **Lỗi/vấn đề còn tồn tại:** lượt đầu Jev chọn FAQ confidence0.89 nhưng vẫn AI equivalence; trace ghi quyết định cuối đã thay thế và không giữ nguyên nhân loại ban đầu nên chưa xác định chính xác vì sao. Code hiện hành có thể xóa selected_key khi có pending followup/revision; cũng cần xác nhận cấu hình/process đã dùng nếu điều tra sâu.
- **Bước tiếp theo cần làm:** nếu được yêu cầu sửa, bổ sung trace quyết định Jev ban đầu/nguyên nhân từ chối, xử lý gate FAQ và giảm evidence payload với retrieval có kiểm coverage; không sửa trong lượt này.

## chat_cli_lab — sửa planner không gọi tool (2026-10-12, hoàn tất có giới hạn)

- **Mục tiêu hiện tại:** sửa lỗi live `plan_sources` bỏ qua ToolRequest và lỗi một đề xuất chứng cứ làm mất yêu cầu tool hợp lệ.
- **Việc đã hoàn thành:** bổ sung hợp đồng/purpose cho ba tool; đưa hướng dẫn gọi tool lên đầu prompt; cho phép tool trả `needs_info` khi thiếu dữ liệu; tách validate chứng cứ và ToolRequest; chỉ tự sửa ref khi có duy nhất một ref đúng kiểu. Test đầu18 32/32; test cuối18 38/38, toàn tests 462/462, acceptance 62/62. Live recovery cho 7/8 câu từng lỗi đã tạo tool results; tất cả sáu kết quả kiểm được là `needs_info` đúng với đầu vào còn thiếu.
- **Việc đang làm:** không còn trong lượt này.
- **File đã sửa/tạo:** `chat_cli_lab/tool_answers.py`, `chat_cli_lab/logic.py`, `chat_cli_lab/providers.py`, `chat_cli_lab/tests/test_tool_answers.py`, `chat_cli_lab/tests/run_live_tool_miss_25_retest.py`, các JSONL/summary/Markdown dưới `chat_cli_lab/description/`, `chat_cli_lab/description/18_data_and_tool_answers.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** AI vẫn lập kế hoạch tool; code kiểm ref và thực thi deterministic tool. Không bịa giá hay nhân chi phí theo kỳ hạn chưa hỗ trợ. FAQ thật/session cũ không dùng hoặc sửa trong live test.
- **Lỗi/vấn đề còn tồn tại:** TOOL-025 (“20 km/ngày, sạc nhà, chi phí năng lượng trong 6 tháng”) vẫn bị planner trả none dù đã đưa ví dụ và hướng dẫn ưu tiên lên đầu prompt. Tool hiện tính theo tháng và không được tự nhân 6 tháng.
- **Bước tiếp theo cần làm:** nếu tiếp tục, xử lý riêng khả năng planner bỏ sót câu chi phí đa kỳ và đánh giá contract cho tổng kỳ hạn; xem log cuối ở `chat_cli_lab/description/18_data_and_tool_answers.md`.

## chat_cli_lab — 100 câu chưa trùng FAQ, kiểm tra live (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** chạy 100 câu hỏi tổng hợp không trùng canonical/alias trong FAQ runtime hiện tại qua luồng live và ghi route, Jev/Vilao calls, bước xử lý, token/cost và lỗi từng câu.
- **Việc đã hoàn thành:** FAQ ban đầu có 302 mục (184 grounded, 118 review_only); chọn và xác minh 100 câu không trùng canonical/alias. Chạy đủ 100 live: Jev 100/100, Vilao 154/154, provider error 0, cost API báo USD 0.01280282; FAQ bền vững vẫn 302 mục. Ghi JSONL từng câu và summary.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/tests/run_live_faq_miss_100.py`, `chat_cli_lab/description/live_faq_miss_100.jsonl`, `chat_cli_lab/description/live_faq_miss_100.summary.json`, `chat_cli_lab/description/live_faq_miss_100_summary.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** câu vắng khỏi canonical/alias vẫn có thể được Jev ghép vào FAQ semantic; đây là hành vi được đo. Mỗi câu chạy từ bản FAQ tạm và store RAM riêng; raw provider response/secret/lịch sử phiên không được lưu.
- **Lỗi/vấn đề còn tồn tại:** 25/25 câu tool/tính toán không tạo tool result; route gồm 21 `none`, 3 `related_only`, 1 `out_of_scope`. 15 câu OOS bị Jev từ chối trực tiếp; một câu mô phỏng vay có Jev `unrelated` confidence 0.55 nên vẫn gọi Vilao 3 lần trước khi kết thúc `out_of_scope`.
- **Bước tiếp theo cần làm:** nếu cần tổng provider cost/call chính xác cho 100 ca trong cùng một lượt, chạy lại cả bộ với logger đã sửa; không suy rộng cost từ lần recheck 9 ca.

## chat_cli_lab — bỏ keyword mơ hồ khỏi guard Jev (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** để Jev `unrelated` đạt ngưỡng kết thúc ngay, trừ khi parser nhận diện được xe/nhu cầu hoặc lượt social/profile.
- **Việc đã hoàn thành:** bỏ regex từ đơn mơ hồ; giữ tín hiệu parser và cụm nhiều từ rõ nghĩa về xe. Thêm regression cho va chạm “mùa thu”, “giải phương trình”, “phần mở đầu”, “gợi ý ngành” và ca in-scope. Replay 50 quyết định live lịch sử offline cho kết quả 50/50 `out_of_scope`. Test riêng và full suite đều đạt.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/logic.py`, `chat_cli_lab/tests/test_faq_reuse.py`, `chat_cli_lab/tests/test_source_answers.py`, `chat_cli_lab/description/jev_lexical_guard.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** token đơn như `gia`, `mua`, `phanh` không đủ làm bằng chứng domain. Các cụm như “mua xe”, “gợi ý xe”, “sạc nhanh” vẫn giữ nhánh AI; “đi tới đâu” cần ngữ cảnh xe trong phiên.
- **Lỗi/vấn đề còn tồn tại:** tập 50 live chỉ gồm câu OOS tổng hợp, nên chưa đo false refusal trên câu hỏi xe. Nếu Jev và parser cùng bỏ sót tín hiệu xe, câu có thể bị từ chối.
- **Bước tiếp theo cần làm:** chạy CLI với câu OOS và câu xe đối chứng; không cần thay đổi thêm nếu trace khớp với các regression.

## chat_cli_lab — live Jev 50 câu ngoài phạm vi (2026-10-12, hoàn tất)

- **Mục tiêu hiện tại:** đo 50 câu tổng hợp ngoài phạm vi qua Jev thật, áp dụng router/ngưỡng hiện hành, không gọi Vilao.
- **Việc đã hoàn thành:** chạy 50/50 request tới Jev, không lỗi; cả 50 Jev chọn `unrelated`, confidence 0.86–1.00 (trung bình 0.98). Router từ chối 35; giữ 15 ở nhánh AI do `domain_signal_conflicts_with_unrelated`. Rà log thấy 15 ca này bị trigger bởi lexical guard mơ hồ như `gia` (giải/giá), `mua` (mùa/mua), `goi y` (gợi ý chung), `phanh` (phần). Chạy mô phỏng offline ngưỡng 0.8–0.99, không gọi API thêm. Vilao 0 call; FAQ bền vững không đổi.
- **Việc đang làm:** không còn; log từng câu, summary và harness đã kiểm tra.
- **File đã sửa/tạo:** `chat_cli_lab/tests/run_live_jev_oos_50.py`, `chat_cli_lab/description/live_jev_oos_50.jsonl`, `chat_cli_lab/description/live_jev_oos_50.summary.json`, `chat_cli_lab/description/live_jev_oos_50_summary.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** giữ cấu hình 0.8 trong lượt đo; tăng threshold làm giảm số lần từ chối (mô phỏng 0.9 → 33/50, 0.99 → 23/50), không xử lý 15 ca bị giữ bởi lexical guard.
- **Lỗi/vấn đề còn tồn tại:** 15 false-positive guard cho bộ OOS tổng hợp cần xử lý riêng nếu người dùng yêu cầu sửa; bộ test chỉ có câu OOS, chưa đo tỷ lệ từ chối nhầm câu về xe/xã giao. Lần sandbox đầu lỗi DNS trước phản hồi; lần chạy lại có network quyền hạn hoàn tất 50/50, tổng cost Jev báo USD 0.00587689.
- **Bước tiếp theo cần làm:** nếu muốn giảm 15 nhánh AI thừa, sửa/đánh giá lexical guard bằng bộ OOS và in-scope đối chứng; chưa chỉnh production trong task test này.

## chat_cli_lab — Jev ngoài phạm vi dừng trước AI (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** Jev xác nhận `unrelated` với độ tin cậy đạt ngưỡng thì trả lời ngoài phạm vi ngay, không gọi Vilao; giữ lớp bảo vệ câu có tín hiệu xe/ngân sách và câu Jev chưa chắc.
- **Việc đã hoàn thành:** xác định live `plan_sources` chạy trước điểm trả `out_of_scope`; chuyển guard production lên sau Jev và trước các lời gọi Vilao. Bảo vệ greeting/profile và câu hỏi quãng đường có tín hiệu domain. Test production xác nhận clear OOS không gọi Vilao. Test riêng 30/30, nhóm session 6/6, source 14/14, suite 452/452 đạt. Nhật ký ở `chat_cli_lab/description/jev_unrelated_short_circuit.md`.
- **Việc đang làm:** không còn; đã chạy test cuối và tự rà lại các nhánh social/domain.
- **File đã sửa/tạo:** `chat_cli_lab/logic.py`, `chat_cli_lab/tests/test_faq_reuse.py`, `chat_cli_lab/description/jev_unrelated_short_circuit.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** dùng ngưỡng `P148_JEV_RELEVANCE_MIN_CONFIDENCE` hiện có (mặc định 0.8); giữ `domain_signal_conflicts_with_unrelated` để tín hiệu catalog/xe/ngân sách đi tiếp AI. Không gọi live API.
- **Lỗi/vấn đề còn tồn tại:** chưa gọi API live; quyết định phụ thuộc Jev gán nhãn đúng. Test dùng provider giả có kiểm soát.
- **Bước tiếp theo cần làm:** chạy CLI live với câu rõ ngoài phạm vi để xác nhận trace Jev thực tế, không cần sửa thêm code nếu route đúng.

## chat_cli_lab — Jev chọn FAQ nhưng bỏ AI equivalence thừa (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** để Jev chọn FAQ phù hợp thì replay trực tiếp, không gọi AI equivalence/source planner thừa.
- **Việc đã hoàn thành:** log live cho thấy validator exact wording khiến câu tương đương vẫn gọi AI. Thêm fast path một lượt cho FAQ schema3 direct khi Jev chấp nhận key và code xác nhận public request, scope/số liệu trùng, replay/fingerprint hợp lệ. Không tạo alias; selection sai điều kiện tiếp tục AI source planner. Test riêng 24/24, hai nhóm liên quan 58/58, toàn suite 449/449 đạt.
- **Việc đang làm:** không còn; đã tự rà lại nhánh, log và test cuối.
- **File đã sửa/tạo:** `chat_cli_lab/logic.py`, `chat_cli_lab/faq_equivalence.py`, `chat_cli_lab/tests/test_faq_equivalence.py`, `chat_cli_lab/tests/test_faq_reuse.py`, `chat_cli_lab/tests/test_natural_writer.py`, `chat_cli_lab/description/jev_selected_faq_fast_path.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** bỏ AI equivalence sau khi Jev đã chấp nhận key; trả FAQ một lượt chỉ sau code replay. Alias vẫn cần quy trình semantic review riêng. FAQ hết hạn, scope khác hoặc nguồn không hợp lệ không được fast path.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy API live sau sửa. Jev vẫn có thể chọn sai về ngữ nghĩa; câu hỏi không đủ điều kiện replay sẽ đi AI source planner. Temp mặc định của sandbox có lỗi quyền trên Windows; lần test cuối đặt TEMP/TMP trong project.
- **Bước tiếp theo cần làm:** chạy lại CLI live để xem `faq_validation.reason=jev_selected_scope_replay`; nếu Jev key không hợp lệ/đổi scope, kiểm `source_selection` như trước.

## chat_cli_lab — đánh giá live 500 câu (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** kiểm 500 câu tổng hợp trên live FAQ → Jev → AI và log route/các bước/provider thực tế.
- **Việc đã hoàn thành:** chạy đủ 500/500 bằng FAQ tạm/RAM. 350 câu canonical/normalized không gọi model; Jev thành công 150/150; Vilao thành công 357/358, một HTTP 403. Route cuối: 256 `faq_hit`, 121 `faq_review_hit`, 19 `source_lookup`, 29 `related_only`, 49 `none`, 26 `out_of_scope`. Sửa phân loại log để Jev chọn FAQ không bị ghi nhầm là FAQ exact; cập nhật summary từ JSONL đã ghi, không gọi API lần hai. Log nêu rõ 0/25 tool results và 49 ca none.
- **Việc đang làm:** không còn; đã kiểm JSONL đủ 500 dòng, summary và cú pháp harness.
- **File đã sửa/tạo:** `WORK_STATUS.md`, `chat_cli_lab/tests/run_live_500_routes.py`, `chat_cli_lab/description/live_500_routes.jsonl`, `chat_cli_lab/description/live_500_routes.summary.json`, `chat_cli_lab/description/live_500_routes_summary.md`.
- **Quyết định quan trọng:** chỉ dùng câu tổng hợp/catalog công khai; không sửa FAQ bền vững, không gửi lịch sử phiên/PII, không lưu raw response/secrets. Cost báo về chỉ cộng trường provider trả; Vilao không trả trường cost.
- **Lỗi/vấn đề còn tồn tại:** 25/25 yêu cầu tính/tool không chạy tool nào; 49 câu kết thúc `none`; cả 25 câu ngoài phạm vi được Jev đánh dấu `unrelated` nhưng vẫn gọi Vilao; 1 HTTP 403 ở `compose_grounded` ca SCOPE-023. AI token do provider báo 9,325,206; context lớn. Lệnh chạy kết thúc bằng UnicodeEncodeError ở bước in console CP1252 sau khi 500 dòng và summary đã ghi; harness đã bật UTF-8 cho lần chạy sau.
- **Bước tiếp theo cần làm:** xem report live trước khi quyết định sửa điều kiện dừng sau Jev, tool routing và giảm context; không tự đổi code runtime trong lượt benchmark này.

## chat_cli_lab — FAQ trùng câu chuẩn đi thẳng, câu khác qua Jev (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** bảo đảm câu nhập trùng FAQ 100% trả ngay đáp án đã kiểm chứng, không gọi Jev/AI; câu khác giữ nhánh Jev rồi AI khi cần.
- **Việc đã hoàn thành:** đọc trạng thái/AGENT, spec/task 04–05; đo baseline 182/182 mục grounded exact đã `faq_hit`. Người dùng chọn so khớp sau chuẩn hóa chữ và cho phép trả cả 118 mục `review_only`. Đã thêm tra câu chuẩn độc lập shortlist, nhánh review có cảnh báo chưa kiểm chứng, và bỏ đường tắt alias để câu khác đi Jev. Kiểm 300/300 câu định tuyến không gọi provider; test riêng 5/5, toàn bộ 447/447 OK. Log ở `description/faq_exact_routing.md`.
- **Việc đang làm:** không còn; đã dừng sau test cuối.
- **File đã sửa/tạo:** `WORK_STATUS.md`, `chat_cli_lab/storage.py`, `chat_cli_lab/faq_hit.py`, `chat_cli_lab/logic.py`, `chat_cli_lab/tests/test_exact_faq_routing.py`, `chat_cli_lab/description/faq_exact_routing.md`.
- **Quyết định quan trọng:** FAQ grounded exact vẫn replay nguồn; review_only exact được trả theo yêu cầu nhưng có route/status/cảnh báo riêng, không gọi là grounded. Câu khác câu chuẩn (kể cả alias) phải đi Jev trước AI.
- **Lỗi/vấn đề còn tồn tại:** 118 mục review vẫn chưa kiểm chứng nguồn đầy đủ; trả ngay có cảnh báo theo yêu cầu. Load test 300 lượt `answer()` rất nhanh trên Windows gặp 2 `PermissionError` khi ghi Markdown view; kiểm định tuyến không ghi file và test CLI thông thường đạt. Chưa chạy Jev/Vilao live trong lượt này.
- **Bước tiếp theo cần làm:** không có bước bắt buộc cho yêu cầu này; nếu cần tải cao nhiều lượt/giây, kiểm riêng lỗi khóa file view trên Windows.

## chat_cli_lab — thay FAQ bằng 300 câu có rà nguồn (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** viết đáp án cho 300 câu trong `faq_question_bank_preview.json`, kiểm nguồn từng câu, thay `state/faq.json` cũ bằng bộ mới mà không bịa dữ kiện.
- **Việc đã hoàn thành:** đọc AGENT/WORK_STATUS và schema3/replay; xây đáp án cho đúng 300 câu, kiểm Data v4 (19 mẫu; fingerprint `1d0c4a1b7f220d94085ce689654858aae48a24da614c42f9daa61e6c88ca75f2`) và nguồn chính thức bổ sung; thay `state/faq.json` cũ nguyên tử. Có 182 mục `grounded` dùng lại được và 118 mục `review_only` có đáp án nêu rõ giới hạn. Kiểm tích hợp JSON tạm, nguồn bị sửa trái phép, file thật và 442/442 unit test cuối đều đạt; log chi tiết ở `description/faq_300_generation.md`.
- **Việc đang làm:** không còn; đã dừng sau khi thay FAQ và kiểm cuối.
- **File đã sửa/tạo:** `WORK_STATUS.md`, `chat_cli_lab/source_answers.py`, `chat_cli_lab/verified_cache.py`, `chat_cli_lab/build_faq_300.py`, `chat_cli_lab/state/faq.json`, `chat_cli_lab/description/faq_300_source_review.json`, `chat_cli_lab/description/faq_300_generation.md`.
- **Quyết định quan trọng:** đáp án thiếu nguồn hoặc phụ thuộc phiên giữ `review_only`/version0, không được FAQ hit; mục active phải replay đúng Data v4. Giữ Data v4 chỉ đọc; không gọi Jev/Vilao hay API live. Nguồn web mới chỉ gắn vào mục review, chưa được runtime replay.
- **Lỗi/vấn đề còn tồn tại:** 118 mục chưa tự động dùng lại vì thiếu nguồn/đầu vào hoặc cần ngữ cảnh phiên; giá/thông số từ snapshot Data v4 không đảm bảo còn là giá hiện hành. Chưa kiểm trực tiếp từng trang sản phẩm cho từng giá. File legacy `state/faq.sqlite3` không xóa được vì Windows báo đang được tiến trình khác sử dụng; CLI mặc định không dùng file này.
- **Bước tiếp theo cần làm:** để dọn file SQLite cũ, đóng tiến trình đang giữ file rồi xóa đúng `state/faq.sqlite3`; không ảnh hưởng FAQ JSON mới. Nếu cần tăng số mục active, phải bổ sung nguồn có cấu trúc và replay cho từng nhóm còn thiếu rồi test riêng.

## chat_cli_lab — bộ câu hỏi FAQ preview (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** tạo 300 câu hỏi tiếng Việt để xem trước và đánh giá luồng mua xe/chat VinFast AI.
- **Việc đã hoàn thành:** 300 câu duy nhất, 25 chủ đề; bao phủ 19 model và nội dung mua xe, fact catalog/policy, tool, hội thoại và các trường hợp thiếu nguồn. Mỗi dòng có trạng thái nguồn dự kiến và route.
- **Việc đang làm:** không còn; chưa chạy live theo yêu cầu hiện tại.
- **File đã sửa/tạo:** `chat_cli_lab/faq_question_bank_preview.json`, `chat_cli_lab/description/faq_question_bank_preview.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** chỉ tạo câu hỏi, không có đáp án; JSON riêng, `runtime_faq=false`; không nạp vào FAQ thật, không gọi API live.
- **Lỗi/vấn đề còn tồn tại:** câu hỏi fact theo model không đảm bảo catalog có mọi trường; tồn kho/đại lý/khuyến mãi/thủ tục và xe xăng có thể thiếu nguồn.
- **Bước tiếp theo cần làm:** người dùng xem bộ câu hỏi; nếu sau đó chạy live, dùng chính bộ này và giữ log route/nguồn/chi phí.

## chat_cli_lab — FAQ JSON làm nguồn lưu chính (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** để người dùng xem/chỉnh FAQ ở JSON và nạp thay đổi đó khi mở lại CLI.
- **Việc đã hoàn thành:** CLI mặc định dùng `state/faq.json`; store nạp rows/aliases JSON vào SQLite RAM và ghi JSON nguyên tử khi thay đổi; giữ SQLite tương thích nếu script yêu cầu rõ `.sqlite3`; thêm test sửa JSON rồi khởi động lại; cập nhật hướng dẫn.
- **Việc đang làm:** không còn.
- **File đã sửa/tạo:** `chat_cli_lab/storage.py`, `main.py`, `tests/test_context_data.py`, `README.md`, `CAU_HOI_TEST_LIVE.md`, `AGENT.md`, `description/json_faq_store.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** JSON là nguồn chuẩn trong CLI mặc định; `faq_view.md` là bản đọc. Chỉnh JSON khi CLI đóng và mở lại để nạp. File SQLite cũ không bị xóa.
- **Lỗi/vấn đề còn tồn tại:** sửa tay metadata nguồn/điều kiện/validation sai có thể khiến FAQ không qua được kiểm tra sử dụng; phải giữ các trường này. Đường dẫn `.sqlite3` tường minh tiếp tục ở chế độ tương thích cũ.
- **Bước tiếp theo cần làm:** người dùng mở lại CLI bình thường; FAQ lưu mới sẽ ghi vào `chat_cli_lab/state/faq.json`.

## chat_cli_lab — writer tự nhiên và alias có giới hạn (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** AI viết lại câu chuẩn/đáp án, kiểm chứng rồi lưu; alias trỏ cùng FAQ, có dedup/giới hạn/TTL và kiểm khi cập nhật.
- **Việc đã hoàn thành:** thêm natural_writer kiểm số/đơn vị/xe/citation/PII và semantic review riêng; source/tool live nhận natural_rewrite; FAQ giữ lời viết lại với proof gắn chứng cứ/hashes. Alias tối đa32/FAQ,30ngày không dùng; tracking hit/time, cleanup orphan. Giữ alias khi evidence/scope/câu gốc không đổi và lời mới được kiểm; đổi chứng cứ thì bỏ alias. Test riêng14/14sau sửa2failures đầu.
- **Việc đang làm:** không còn test/API chạy; cuối94/94riêng,442/442unit,62/62acceptance,0failure/error. Live writer/verifier4/6→3/6→6/6→6/6; recheck outputs qua guard cuối6/6offline. Lặp FAQ0writer/verifier; bảo toàn raw/canonical alias có test. Bàn giao và dừng.
- **File đã sửa/tạo:** natural_writer.py, providers.py, logic.py, verified_cache.py, faq_equivalence.py, faq_hit.py, storage.py; tests/test_natural_writer.py, live_natural_writer.py, run_natural_writer_checks.py, measure_alias_storage.py, recheck_live_writer_artifact.py; README, AGENT, LOGIC_AND_JEV, PLAN_FAQ_GATE_AI, spec/task12–14; description/17_natural_writer.md và natural_writer_checks; WORK_STATUS.md.
- **Quyết định quan trọng:** lưu ngay khi kiểm chứng, không coi im lặng là hài lòng. Lời rewrite cần thêm1AI verification call; FAQ hit không gọi writer/verifier. Không đổi Data/.env/FAQ thật, không Git mutation. Giữ legacy QueryFrame writer literal cho fixtures, thay source/tool production.
- **Lỗi/vấn đề còn tồn tại:** semantic verifier cũng là model, không bảo đảm tuyệt đối; live là development tự soạn, source selection controlled. Giữ partcount/order, không đổi24.100.000sang24,1triệu. Alias bounds benchmark1FAQ100attempts→32alias, SQLite32768→73728bytes, JSON6530→40609bytes, answer không đổi; không suy kích thước cố định/FAQ. Kế hoạch thu gọn toàn context nguồn chưa triển khai. Lỗi feedback-target/import-test/literal canonical/date-ID/condition allowances đã sửa và kiểm cuối.
- **Bước tiếp theo cần làm:** mở lại CLI để nạp writer mới; xem writer.verification và FAQ saved/reuse. Log description/17_natural_writer.md. Không tự làm kế hoạch nguồn hoặc phần mới.

## chat_cli_lab — FAQ tương đương và alias (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** cải thiện dữ liệu Jev nhận, AI kiểm tương đương khi chưa có alias; kiểm nhiều câu giống/cùng nghĩa/khác nghĩa và điều kiện; ghi log test thật.
- **Việc đã hoàn thành:** answer_contract cho Jev, compact AI review, alias SQLite gắn scope/payload, replay trước/sau review; alias hit không gọi model; guard privacy/TTL/fingerprint/disputed/rewrite. Test giữa chặng 62/62 riêng, 410/410 unit, 62/62 acceptance. Live component lượt1 24/25, lượt2 25/25 sau prompt không dấu; Jev riêng vẫn có lựa chọn nhầm nên không dùng riêng cho alias mới.
- **Việc đang làm:** không còn test/API chạy; kiểm cuối63/63riêng,411/411unit,62/62acceptance,0failure/error. Live tích hợp9/9; cạnh tranh4FAQ12/12; các alias tương đương lặp có[0Jev,0Vilao]. Bàn giao và dừng.
- **File đã sửa/tạo:** faq_equivalence.py, logic.py, providers.py, faq_hit.py, storage.py, json_data.py; tests/test_faq_equivalence.py, live_faq_equivalence.py, live_faq_alias_reuse.py, live_faq_competing.py, run_faq_equivalence_checks.py; README, AGENT, LOGIC_AND_JEV, PLAN_FAQ_GATE_AI, spec/task04–05; description/17_faq_equivalence.md và faq_equivalence_checks; WORK_STATUS.md.
- **Quyết định quan trọng:** giữ ngưỡng Jev và AI review0.90; không alias chỉ vì cùng chủ đề. Câu mua hết bao nhiêu mơ hồ về tổng chi phí không mặc định giá mua. Chỉ direct source FAQ trong scope replay được nhận alias; tool/related-only chưa nhận alias. Quyền live mới cho câu/context tổng hợp và vài FAQ/chứng cứ công khai tới OpenRouter/Jev và Vilao; không sửa Data/.env/FAQ thật hoặc gửi lịch sử chat thật.
- **Lỗi/vấn đề còn tồn tại:** shortlist bounded4 có thể bỏ lỡ FAQ; semantics do model, bộ live tự soạn có ca dùng chỉnh prompt, không holdout độc lập. Kế hoạch thu gọn chứng cứ đầy đủ vẫn chưa triển khai. Test đầu toàn bộ gặp TEMP sandbox24errors và fallback schema2 gây3fails; đã sửa TEMP test và giới hạn fallback schema3; thiếu import WriterClient1error đã sửa.
- **Bước tiếp theo cần làm:** mở lại CLI để dùng code mới; kiểm câu paraphrase rõ nghĩa rồi lặp, xem faq_equivalence và verified_alias_question. Log description/17_faq_equivalence.md. Không tự triển khai kế hoạch thu gọn toàn context nguồn.

## chat_cli_lab — kế hoạch thu gọn chứng cứ và chẩn đoán FAQ tương đương (2026-10-11)

- **Mục tiêu hiện tại:** ghi kế hoạch thu gọn chứng cứ có mở rộng; xác định vì sao Jev chưa reuse câu tương đương.
- **Việc đã hoàn thành:** ghi kế hoạch vào PLAN_FAQ_GATE_AI.md; đọc code JevClient và verified_cache. Log có ứng viên đúng nhưng selected confidence 0.30 không qua ngưỡng; schema3 còn chặn request wording khác ở check_answer.
- **Việc đang làm:** làm rõ phạm vi sửa Jev/FAQ và nghĩa giá mua so với lăn bánh trước thay runtime.
- **File đã sửa/tạo:** chat_cli_lab/PLAN_FAQ_GATE_AI.md; WORK_STATUS.md.
- **Quyết định quan trọng:** thu gọn theo ý nghĩa có đường đọc thêm, không khôi phục gate trùng từ khóa. Không chỉ hạ ngưỡng Jev; cùng chủ đề chưa đủ để cùng đáp án. Chưa sửa code/FAQ thật/Data/.env hoặc gọi API.
- **Lỗi/vấn đề còn tồn tại:** FAQ schema3 chỉ hit exact wording; cải thiện prompt Jev đơn lẻ không vượt được validator. Câu “mua hết bao nhiêu” có thể hỏi giá mua hoặc tổng chi phí, chưa chốt cách xử lý.
- **Bước tiếp theo cần làm:** sau khi rõ phạm vi, thiết kế kiểm tương đương và scope/alias rồi triển khai/test/log riêng; kế hoạch thu gọn chứng cứ chưa triển khai.

## chat_cli_lab — sửa ba chỗ FAQ, lưu ngay khi đã kiểm (2026-10-11, hoàn tất controlled)

- **Mục tiêu hiện tại:** lưu đáp án nhiều chứng cứ dù chưa phản hồi; lặp câu hit FAQ trước Vilao; bất mãn thì dispute, AI sửa và cập nhật sau kiểm chứng.
- **Việc đã hoàn thành:** thêm verified_cache schema3 với request/scope/hash và replay nguồn/tool; source production lưu ngay không đợi accept/close. Nhánh FAQ chạy trước source AI; exact câu đã kiểm không cần model. Gộp feedback vào plan_sources thay assess_feedback riêng; giữ hỏi/chê trong context và key cập nhật. Bổ sung tool replay và visibility schema3; legacy không tự nâng chuẩn.
- **Việc đang làm:** không còn test/API đang chạy; đã kiểm cuối 41/41 riêng, 389/389 unit, 62/62 acceptance, không failure/error. Controlled lifecycle có số lượt Vilao [2,0,2,0]: mới/lặp/chê/lặp bản sửa. Bàn giao và dừng.
- **File đã sửa/tạo:** verified_cache.py; providers.py, logic.py, storage.py, faq_hit.py, legacy_faq.py, main.py, json_data.py; tests/test_source_answers.py, tests/test_faq_reuse.py; README, AGENT, LOGIC_AND_JEV, PLAN_FAQ_GATE_AI, report_faq, spec/task14; description/17_faq_reuse.md và faq_reuse_checks; WORK_STATUS.md.
- **Quyết định quan trọng:** theo xác nhận mới nhất, lưu ngay khi verified, im lặng không phải user_confirmed. Không sửa Data/.env/FAQ thật; kiểm RAM/temp/providers controlled. Code giữ provenance/scope và phép tính. FAQ v0/v1 cũ bị chặn; cập nhật khi có bằng chứng mới, không chỉ đổi version.
- **Lỗi/vấn đề còn tồn tại:** chưa live API; source semantic relevance/feedback vẫn do AI, code không chứng minh toàn bộ ý nghĩa. Câu phiên riêng/PII/scope không replay được không vào FAQ công khai. Paraphrase chưa có alias có thể miss; tool review có thể thêm call. FAQ cũ không tự nâng chuẩn.
- **Bước tiếp theo cần làm:** mở lại CLI live để nạp code mới, hỏi một câu công khai rồi lặp đúng câu/điều kiện; kiểm faq_save/FAQ hit và JSON. Xem description/17_faq_reuse.md; không tự làm phần khác.

## chat_cli_lab — chẩn đoán luôn gọi 3 lượt Vilao (2026-10-11, chỉ phân tích)

- **Mục tiêu hiện tại:** xác định nguyên nhân thực tế các lượt người dùng không hit FAQ.
- **Việc đã hoàn thành:** đọc SQLite bằng mode=ro và 3 JSON phiên gần nhất, không in nội dung câu hỏi. DB có10mục:4grounded/6abstention, tất cả validation_version=0,0matching fingerprint và0eligible FAQ. Lượt source direct chọn2/5/2record hoặc4record có price tool; đều not_verified_reusable_lookup, đóng phiên no_verified_candidate. Admission source hiện chỉ1fact catalog nên quá hẹp với output thực.
- **Việc đang làm:** trả lời nguyên nhân; không test/API đang chạy.
- **File đã sửa/tạo:** chỉ WORK_STATUS.md.
- **Quyết định quan trọng:** không sửa code, DB, JSON hoặc nới nguồn kiểm chứng trong lượt giải thích. Không coi số mục DB là số FAQ được phép dùng.
- **Lỗi/vấn đề còn tồn tại:** FAQ cũ không đủ chuẩn hiện hành; đáp án mới nhiều chứng cứ không được admission nên mỗi FAQ miss tiếp tục gọi selector/writer và lượt sau thêm feedback.
- **Bước tiếp theo cần làm:** nếu triển khai sửa, admission phải hỗ trợ đáp án nhiều chứng cứ có nguồn/đúng điều kiện và revalidation, đồng thời tránh gọi feedback cho mọi câu mới; không tự công nhận FAQ cũ chưa kiểm.

## AI logs sau khi push — đang chờ xác nhận gửi (2026-10-11)

- **Mục tiêu hiện tại:** tìm nguyên nhân trang Phoenix Agent vẫn hiển thị 44 AI logs sau các lần push và khôi phục việc gửi log.
- **Việc đã hoàn thành:** xác nhận nhánh `NguyenMinhHien` sạch và đồng bộ `origin`; `.git/hooks/pre-push` có gọi quét Antigravity và `submit_log.py`; `.env` có cấu hình máy chủ, API key và thư mục `.ai-log`. Archive ngày 30/9 có 44 bản ghi. `session.jsonl` hiện có 297 bản ghi Codex chưa gửi (167 `UserPromptSubmit`, 130 `Stop`, từ 30/9 đến 11/10), không trùng nguyên bản với archive. Trong môi trường terminal Codex hiện tại, `python` không có trên PATH, `py -3` không tìm thấy Python, còn `_pyrun.sh`/hook bỏ qua lỗi. Conda Python có `python-dotenv` và đọc được `.env`.
- **Việc đang làm:** chờ người dùng xác nhận rõ việc gửi 297 bản ghi tới `https://ai-logs.note.transformerlabs.ai/api/ingest` và cung cấp output của lần `git push` gần nhất để xác định lỗi hook trong terminal đã dùng.
- **File đã sửa/tạo:** chỉ cập nhật `WORK_STATUS.md`; không sửa `.ai-log`, `.env`, hook hay script của dự án. Lần thử `submit_log.py` bị lỗi DNS trong sandbox và tự phục hồi đầy đủ 297 log.
- **Quyết định quan trọng:** không chạy đường gửi khác để vượt qua auto-review. Bản ghi có prompt, email định danh `student` và đường dẫn transcript; cần xác nhận đích/payload trước khi gửi.
- **Lỗi/vấn đề còn tồn tại:** auto-review từ chối lệnh gửi 297 log vì người dùng chưa ủy quyền rõ payload và đích nhận; chưa kiểm được trang web đã tăng log. Chưa xác nhận môi trường Git của lần push thực tế có cùng lỗi Python với terminal Codex.
- **Bước tiếp theo cần làm:** sau khi có xác nhận, dùng đúng script `scripts/submit_log.py` với môi trường Python đọc `.env`, xác nhận số log được máy chủ nhận và file pending được archive; kiểm output push để sửa đường gọi Python lâu dài mà không động vào file trường cung cấp nếu chưa được phép.

## chat_cli_lab — bỏ gate câu chữ, AI chọn chứng cứ (2026-10-11, hoàn tất controlled)

- **Mục tiêu hiện tại:** theo yêu cầu người dùng, AI đọc câu gốc/ngữ cảnh rồi chọn catalog/tài liệu và tool; không qua gate lexical QueryFrame cũ.
- **Việc đã hoàn thành:** nối WriterClient.plan_sources vào live sau FAQ; Jev unrelated cũng được AI phân tích. source_answers cấp tài liệu có nguồn, kiểm ID, tool giá nearest/min/max/bounds; giữ nguồn khi writer sai. JSON ghi lựa chọn/chứng cứ. FAQ một fact công khai vẫn lưu theo feedback/topic change/close và kiểm lại nguồn/điều kiện; test đã lưu rồi hit lại. Bỏ resume/negation lexical gate trên đường mới. Có 442 record chứng cứ hiện tại, bao gồm cấu hình pin/sạc và tên catalog.
- **Việc đang làm:** không test/API đang chạy; kiểm cuối14/14riêng,362/362unit,62/62acceptance đạt, không inference live. Bàn giao và dừng.
- **File đã sửa/tạo:** source_answers.py, providers.py, logic.py, public_faq.py, json_data.py, main.py; tests/test_source_answers.py; README, LOGIC_AND_JEV, AGENT, report_faq; description/ai_source_selection_checks; WORK_STATUS.md.
- **Quyết định quan trọng:** giữ kiểm nguồn/numeric/tool input; nearest không đặt khoảng ±, xếp5 mẫu gần nhất trong catalog theo giá mua gồm pin national. Data v4/.env/FAQ thật không sửa; tests RAM/providers controlled. QueryFrame cũ còn cho fixtures và offline, không dùng để chặn production WriterClient mới.
- **Lỗi/vấn đề còn tồn tại:** chưa đo model API live của luồng mới; AI chọn mức liên quan có thể sai. Tool18 input refs hiện giữ hợp đồng kiểu dữ liệu. Không hỗ trợ khoảng gần mục tiêu theo giá khác điều kiện hoặc mọi cấu hình tool giá. Full evidence context tăng token. Không tự lưu tài liệu related-only/kịch bản ngân sách vào FAQ.
- **Bước tiếp theo cần làm:** mở lại CLI live để nạp code mới; xem description/17_ai_source_selection.md và ai_source_selection_checks/summary.json. Không tự làm phần khác.

## chat_cli_lab — phân tích truy vấn loanh quanh 30 triệu (2026-10-11)

- **Mục tiêu hiện tại:** xem nguyên nhân log người dùng gửi, chưa sửa runtime.
- **Việc đã hoàn thành:** đối chiếu parse.py, planner.verified_conditions và executor nhánh list/recommend. Xác nhận list không hỗ trợ purchase_budget; recommend có lọc ngân sách. Parser/validator đang mặc định số tiền ngân sách thành trần <=, chưa giữ nghĩa gần một mức giá.
- **Việc đang làm:** bàn giao phân tích hai lỗi: lệch khả năng planner/executor và đổi nghĩa loanh quanh thành không quá.
- **File đã sửa/tạo:** chỉ WORK_STATUS.md.
- **Quyết định quan trọng:** không gọi API/test live, không sửa code hay FAQ/Data. Không tự chọn biên độ giá cho từ loanh quanh.
- **Lỗi/vấn đề còn tồn tại:** câu list có purchase_budget trả thiếu chứng cứ dù nguyên nhân là bộ lọc chưa hỗ trợ; ngữ nghĩa giá xấp xỉ chưa có trong hợp đồng thực thi.
- **Bước tiếp theo cần làm:** nếu triển khai, thống nhất semantics giá gần mức mục tiêu, hỗ trợ lọc list và kiểm riêng các câu giới hạn/khoảng/xấp xỉ; chưa triển khai trong lượt phân tích này.

## chat_cli_lab — kiểm chi phí Jev và AI (2026-10-11, hoàn tất tra cứu)

- **Mục tiêu hiện tại:** so chi phí chỉ Jev và Jev+AI theo model/giá đang cấu hình, không gọi inference để đo.
- **Việc đã hoàn thành:** kiểm clients chỉ in model/endpoint; Jev typesafe/jev-1.13 OpenRouter giá0.042USD/1Minput, outputfree. Vilao gmm/cx/gpt-6-luna metadata và trang model xác nhận140đ/1Minput,210đ/1Moutput và tối thiểu10đ/request (giá đang ưu đãi). Đối chiếu sample17_fix_checks có3AI calls cho luồng đầy đủ, lượng token dưới phí tối thiểu mỗi call. Giá minh họa dùng26.000đ/USD: Jev543input≈0.59đ, full3AI≈30.59đ; feedback thêm≈10đ.
- **Việc đang làm:** không API inference hay test đang chạy; trả lời kết quả tra cứu.
- **File đã sửa/tạo:** chỉ WORK_STATUS.md; không đổi runtime/Data/FAQ/.env.
- **Quyết định quan trọng:** GET metadata chỉ đọc không phát sinh model call; không lộ key, không dùng giá OpenAI trực tiếp cho Vilao. Quy đổi26.000 là giả định minh họa, chưa đối soát hóa đơn.
- **Lỗi/vấn đề còn tồn tại:** giá ưu đãi có thể đổi; context/token/callcount thay đổi chi phí. Chính log rẻ nhất lỗi có planner+review, không writer nên khoảng20.6đ, không phải full30.6đ. Phí nạp tiền/thuế và hóa đơn thực chưa xác minh.
- **Bước tiếp theo cần làm:** bàn giao các mức minh họa, không sửa code; nếu cần hóa đơn phải xem usage billing tương ứng.

## chat_cli_lab — sửa truy vấn xe rẻ nhất (2026-10-11, hoàn tất controlled)

- **Mục tiêu hiện tại:** bổ sung chọn giá thấp nhất/cao nhất có nguồn, không trả list chưa lọc; đã hoàn tất sửa ca được gửi.
- **Việc đã hoàn thành:** QueryFrame minimum/maximum cho price_vnd, planner/prompt/guard và EvidenceExecutor chọn bằng số có nguồn; giữ ties/điều kiện/scope, header giới hạn catalog; không FAQ phép cực trị. Kiểm10/10riêng,348/348tests,62/62acceptance. Controlled output: Amio/Amio S cùng11.600.000VNĐ gồm pin trong dữ liệu. Đã sửa hồi quy status khi thiếu giá, national scope trống và tên lạ bị bỏ scope.
- **Việc đang làm:** không test/API đang chạy; bàn giao và dừng sau sửa lỗi.
- **File đã sửa/tạo:** contract.py,planner.py,providers.py,executor.py,logic.py,tests/test_price_extrema.py; README,DATA_CONTRACT,description/17_price_extrema.md vàprice_extrema_checks/{summary.json,targeted/tests/acceptance_final.json/txt,controlled_example.json}; WORK_STATUS.md.
- **Quyết định quan trọng:** chỉ extrema giá, giữ source/đồng giá; không đoán giá thiếu thành0, không trộn giá vùng khác nếu chưa chỉ định. Không sửa FAQ xã giao/Data/.env/FAQ thật; tests RAM/deepcopy, không API câu mới ngoài5baseline đã cho phép, không branch/commit/push/stash.
- **Lỗi/vấn đề còn tồn tại:** chưa đo planner/review API live cho phép mới; nhận dạng superlative/named scope hữu hạn. Không hỗ trợ extrema field khác hoặc phủ định; chỉ giá xác minh trong catalog, không giá thị trường. Tool18/live và offline giới hạn như log trước.
- **Bước tiếp theo cần làm:** người dùng mở lại CLI live và kiểm câu vừa gửi, xem description/17_price_extrema.md; không tự làm FAQ xã giao hoặc phần mới.

## chat_cli_lab — sửa trả lời catalog tràn lan (2026-10-11, hoàn tất controlled)

- **Mục tiêu hiện tại:** câu tổng quan catalog xem nhanh, yêu cầu đầy đủ xem toàn danh sách; đã hoàn tất sửa, FAQ xã giao để sau.
- **Việc đã hoàn thành:** presentation sau writer validation, tối đa5mẫu có nguồn lấy từ fact, tránh lặp prefix tên; full request vẫn19mẫu. Giữ full bundles/output/source trong JSON; trace không lặp toàn proposal. Test đầu7ca có2failures/2errors, tự phản biện11ca còn2failures về source lead-in và phủ định full; đã sửa. Kiểm cuối12/12riêng,338/338unit,62/62acceptance,0failure/error; ví dụ controlled preview/full xuất thành JSON.
- **Việc đang làm:** không còn test/API chạy; bàn giao và dừng sau sửa trình bày.
- **File đã sửa/tạo:** catalog_presentation.py,logic.py,main.py,json_data.py,tests/test_catalog_presentation.py; README,DATA_CONTRACT,description/17_catalog_presentation.md vàcatalog_presentation_checks/{summary.json,targeted/tests/acceptance_final.json/txt,controlled_examples.json}; WORK_STATUS.md.
- **Quyết định quan trọng:** formatter không lọc evidence/đổi FAQ gate; không tạo taxonomy, xếp hạng hoặc claim phù hợp. Không cắt list filtered/multi/danh sách ngắn/lookup. Không FAQ xã giao, không sửa Data/.env/FAQ thật; không API câu mới ngoài5baseline được duyệt, không branch/stash/commit/push.
- **Lỗi/vấn đề còn tồn tại:** chưa kiểm API live câu catalog mới; nhận diện full request hữu hạn. Offline rule lịch sử chưa dùng formatter này; list filtered/multi dài vẫn trả đủ. Preview không phải recommendation. Giới hạn tool18/backend cũ giữ như log trước.
- **Bước tiếp theo cần làm:** người dùng mở lại CLI live để dùng bản mới; xem description/17_catalog_presentation.md vàcatalog_presentation_checks/summary.json. FAQ xã giao để sau theo yêu cầu.

## chat_cli_lab — sửa lỗi sau17 (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** xử lý hai ca live còn lệch và tránh đưa thông số khác điều kiện khi chỉ có phần liên quan; đã hoàn tất các ca được yêu cầu kiểm.
- **Việc đã hoàn thành:**2regressions test đầu23ca có2failures; tách units.status chứng cứ trực tiếp khỏi relevance; giữ câu hỏi con/missing details trong câu trả lời; prompt AI chọn đoạn giải thích đúng điều kiện. Kiểm cuối23/23riêng,326/326unit,62/62acceptance; prospective8/8,holdout4/4. Live5/5checks nguyên bản,22/22API calls thành công,writer3/3applied; DC không còn4.5giờ, giá chưa gồm pin không dùng lại giá gồm pin.
- **Việc đang làm:** không còn test/API chạy; bàn giao và dừng sau sửa lỗi17.
- **File đã sửa/tạo:** logic.py,evidence_review.py,providers.py,tests/test_evidence_relevance.py; README,DATA_CONTRACT,LOGIC_AND_JEV,description/17_cleanup_and_docs.md và17_fix_checks/{summary.json,targeted/tests/acceptance_final.json/txt,16_offline_evaluation.json,16_live_evaluation.json}; WORK_STATUS.md.
- **Quyết định quan trọng:** không đổi frozenchecks, không ép model direct hoặc cắt đoạn nguồn; status=no_evidence vẫn có route/relevance=related_only; API chỉ5baseline công khai tới Jev/OpenRouter/Vilao đã duyệt, FAQ RAM; Data/.env chỉ đọc, không commit/push/branch/stash.
- **Lỗi/vấn đề còn tồn tại:** không còn lỗi trong các ca kiểm mới; prompt chưa bảo đảm mọi cách nói, shortlist lexical hữu hạn. Baselineoffline14/15 do FAQ admission offline có chủ ý; tool18 API chưa đo, backend cũ thiếu src.services ngoài phạm vi; chi phí invoice chưa biết. Phần17_checks trước là lịch sử trước sửa, kết quả hiện hành17_fix_checks.
- **Bước tiếp theo cần làm:** người dùng mở lại CLI để dùng bản mới; xem description/17_cleanup_and_docs.md đoạn sửa lỗi và17_fix_checks/summary.json. Dừng sau sửa, không tự làm phần mới.

## chat_cli_lab — phần17 cleanup và tài liệu (2026-10-11, hoàn tất phạm vi cleanup)

- **Mục tiêu hiện tại:** dọn production interpret/compose và nhánh intent cũ, giữ offline/tool18; đồng bộ tài liệu và test lại. Đã hoàn tất phạm vi17, không tuyên bố mọi live check đạt.
- **Việc đã hoàn thành:** live chính dùng validated QueryFrame/tool refs; tách offline_runtime, test adapter lịch sử riêng; bỏ dead cache bridge; chuyển policy trả góp vào EvidenceExecutor; trace “Kế hoạch dùng”; sửa prompt review từng unit khi live làm mất phần giá. Kiểm cuối8/8cleanup,324/324unit,62/62acceptance; controlled8/8,holdout4/4,baselineoffline14/15. Live cuối22/22API calls thành công,checks3/5; multi rerun riêng1/1đạt.
- **Việc đang làm:** không còn test/API chạy; bàn giao và dừng sau17.
- **File đã sửa/tạo:** chat_cli_lab/{logic.py,offline_runtime.py,planner.py,providers.py,offline_rules.py,executor.py,main.py,evaluation_cases16.json}; tests/{compatibility_fixtures.py,test_cleanup.py,test_queryframe_planner.py,test_composition.py,test_flow.py,test_routing.py,test_faq_hit.py}; acceptance/{test_target_behavior.py,test_invariants.py,README.md}; README,AGENT,LOGIC_AND_JEV,PLAN_FAQ_GATE_AI,report_faq; spec/task/description17 và description/17_checks artifacts; WORK_STATUS.md. Thay đổi src/tools và docs proposal có từ trước lượt17 được giữ.
- **Quyết định quan trọng:** production CLI không chọn adapter lịch sử; providers controlled không thay API evidence. Chỉ5ca baseline công khai tới Jev/OpenRouter và Vilao đã cho phép; FAQ RAM, Data/.env chỉ đọc. Giữ checks baseline và output nguồn, không ép live5/5. Không branch/stash/commit/push.
- **Lỗi/vấn đề còn tồn tại:** live faq_changed_condition và missing_fast_charge trả related_only nên lệch checks cũ; đoạn sạc tiêu chuẩn4.5giờ được ghi rõ nhưng vẫn có nguy cơ nhầm khi hỏi DC. Baselineoffline FAQhit vẫn14/15; tool18 API chưa đo, shortlist lexical hữu hạn, backend cũ thiếu src.services ngoài phạm vi. Chi phí invoice chưa biết.
- **Bước tiếp theo cần làm:** xem chat_cli_lab/description/17_cleanup_and_docs.md và17_checks/summary.json; người dùng có thể mở lại CLI để kiểm thực tế. Dừng sau17, không tự sửa semantics/checks hoặc làm phần mới.

## chat_cli_lab — kiểm lại các phần01–16 và18 (2026-10-11, hoàn tất offline)

- **Mục tiêu hiện tại:** test lại một lượt các phần theo yêu cầu người dùng; đã chạy riêng từng file, chung/acceptance và đánh giá hội thoại.
- **Việc đã hoàn thành:**27/27file riêng đạt (25unit files +2acceptance); sau sửa runner,316/316unit tests +62/62acceptance đạt. Hội thoại controlled8/8,holdout02 4/4; baseline frozenoffline14/15. Phát hiện/sửa fixture evaluation16 thiếu feedback và session_close; thêm1test hồi quy gọi runner thật.
- **Việc đang làm:** không còn test/API đang chạy; bàn giao log lượt kiểm mới.
- **File đã sửa/tạo:** chat_cli_lab/evaluation16.py, tests/test_evaluation16.py; description/recheck_all_2026_10_11/{README.md,groups.json,groups.txt,tests.json,tests.txt,acceptance.json,acceptance.txt,16_offline_evaluation.json,summary.json}; log16/18, README, AGENT; WORK_STATUS.md.
- **Quyết định quan trọng:** không đổi nhãn/checks để ép pass; dùng topic_change/session_close thật cho FAQ controlled. Không sửa runtime sản phẩm. Tests chặn API network, Data/FAQ thật giữ nguyên trong lượt cuối; không làm17/commit/push.
- **Lỗi/vấn đề còn tồn tại:** baseline faq_same_condition offline vẫn không đạt FAQhit vì không có AI verification để lưuFAQ; đường cache controlled hiện hành đạt. Model/API live18 chưa đo, tool grammar hữu hạn; backend callers cũ còn thiếu src.services như log18.
- **Bước tiếp theo cần làm:** xem description/recheck_all_2026_10_11/README.md và summary.json; nếu người dùng gửi log CLIlive thì kiểm ca cụ thể. Dừng sau lượt kiểm này, không tự triển khai17.

## chat_cli_lab — phần18 Data + tools (2026-10-11, hoàn tất triển khai và kiểm offline)

- **Mục tiêu hiện tại:** triển khai phần18 theo “ok làm nó đi”; đã bàn giao so sánh/chi phí năng lượng/trả góp từ Data + tool.
- **Việc đã hoàn thành:** tái hiện missing src.services; injection hẹp gọi ba tool thật; typed input refs + allowlist, planner envelope, known/unknown riêng, provenance/energy fingerprint, bounded review repair, writer gate, sessionJSON/trace và không lưu scenario FAQ. Test riêng32/32, suite315/315, acceptance62/62 đạt; lỗi ban đầu và cách sửa ghi log18.
- **Việc đang làm:** hoàn tất kiểm artifacts/tài liệu và bàn giao; không API live đang chạy.
- **File đã sửa/tạo:** src/tools/catalog.py, cost_calculator.py; chat_cli_lab/tool_answers.py, logic.py, providers.py, parse.py, data_source.py, json_data.py, main.py, tests/test_tool_answers.py; spec/task/description18, README, DATA_CONTRACT, AGENT; description/18_{targeted,tests,acceptance}_final.json/txt; WORK_STATUS.md.
- **Quyết định quan trọng:** reuse shared formulas qua injection, không tạo src.services giả. Giá thiếu nguồn cần input rõ; xe xăng tham chiếu không thành Honda; kết quả mô phỏng không FAQ. Data v4/.env chỉ đọc; không commit/push/branch; không làm17.
- **Lỗi/vấn đề còn tồn tại:** chưa đo planner/review18 API live; model test controlled. Grammar input hữu hạn, số định dạng hàng nghìn/lãi theo tháng chưa được chứng minh. Backend/tool callers cũ không injection còn phụ thuộc repository thiếu; không sửa endpoint/frontend. Không có bộ giá mặc định xác minh trong checkout.
- **Bước tiếp theo cần làm:** người dùng thoát CLI cũ, chạy lại .\run.ps1 -Mode live --trace; nếu có log live18 lỗi thì xử lý từ log, không tự làm17. Giữ lịch sử đánh giá cũ; artifacts18 phản ánh lần kiểm mới.

## chat_cli_lab — tạo tài liệu phần18: Data + tool answers (2026-10-11)

- **Mục tiêu hiện tại:** tạo spec/task/description18 cho AI trả lời từ Data và kết quả tool so sánh xe, chi phí điện–xăng và trả góp; người dùng chọn tài liệu trước, chưa triển khai.
- **Việc đã hoàn thành:** đọc trạng thái/AGENT, kiểm ba tool và endpoint/frontend references, đối chiếu energy_profiles với DataSource; tạo18_data_and_tool_answers.md ở cả ba thư mục và chỉ mục README/AGENT.
- **Việc đang làm:** không còn thao tác chạy; đã kiểm đủ ba tài liệu cùng tên18, các liên kết nội bộ và chỉ mục/status đều đạt; git diff --check đạt. Bàn giao tài liệu, chờ yêu cầu triển khai; không có code/test/API runtime18 chạy.
- **File đã sửa/tạo:** chat_cli_lab/spec/18_data_and_tool_answers.md, task/18_data_and_tool_answers.md, description/18_data_and_tool_answers.md; chat_cli_lab/README.md, AGENT.md; WORK_STATUS.md.
- **Quyết định quan trọng:** AI chọn yêu cầu/tool và đọc Data+ToolResult; code tính, giữ input provenance/assumptions/warnings. Giữ known Evo khi Honda thiếu; xe xăng tham chiếu không thành dữ liệu Honda. Nối adapter/schema trước dùng tool, không phục hồi toàn backend hay làm17. FAQ tính cá nhân vẫn không lưu dùng chung.
- **Lỗi/vấn đề còn tồn tại:** src/services không có nhưng compare/cost import vào đó; giá mặc định tool chưa có bộ dữ liệu xác minh trong checkout; Data v4 energy_profiles khác schema tool cũ và chưa nằm trong fingerprint lab. Chưa chạy import/tool, chưa kiểm endpoint/UI, chưa test runtime18;283+62 là kết quả trước tạo tài liệu, không phải phần18.
- **Bước tiếp theo cần làm:** bàn giao bộ tài liệu18; khi người dùng yêu cầu triển khai, kiểm dependencies/source schema, chốt contract/adapter rồi thực hiện chu trình test/log theo task18. Phần17 vẫn chưa triển khai.

## chat_cli_lab — cơ chế phản hồi tự nhiên và cập nhật FAQ (2026-10-11, hoàn tất kiểm offline)

- **Mục tiêu hiện tại:** mọi trường hợp chưa chắc chắn qua AI; dùng phản hồi tự nhiên để sửa FAQ. Người dùng vừa đổi yêu cầu: không phản hồi vẫn lưu/dùng lại; không hài lòng thì chạy AI và cập nhật câu hỏi/đáp án.
- **Việc đã hoàn thành:** AI feedback tự nhiên; ứng viên lưu khi accept/chuyển câu/thoát, nguồn revalidate trước commit. FAQ bị chê disputed, buộc AI tái phân tích câu gốc/phản hồi, bản thay thế ghi nguyên tử. Mọi lỗi planner production và pending/signed/needs_info/thiếu chứng cứ trả góp qua AI; greeting/profile chưa chắc có AI session assessment. Bỏ feedback_pending và câu hỏi mẫu theo log người dùng; other tiếp tục planner, planner/review nhận được câu hỏi mới thì cũng lưu ứng viên trước.24/24 test mới, suite283/283 và62/62 acceptance đạt.
- **Việc đang làm:** không có test/API chạy; hoàn tất log/tài liệu và bàn giao, chờ người dùng mở lại CLI.
- **File đã sửa/tạo:** chat_cli_lab/feedback.py, providers.py, public_faq.py, storage.py, logic.py, json_data.py, main.py, evaluation16.py; tests/test_feedback_faq.py, fixtures_pipeline.py, test_faq_storage.py, test_legacy_faq.py, test_evidence_relevance.py, test_context_data.py, test_baseline.py, test_composition.py, test_evaluation16.py; README/DATA_CONTRACT/AGENT/report/spec/task14 và description/16_feedback_faq.md, log/artifacts tests; WORK_STATUS.md.
- **Quyết định quan trọng:** người dùng xác nhận không phản hồi lưu khi chuyển câu/thoát; không đồng nghĩa hài lòng. Bị chê ngừng dùng FAQ và kiểm chứng bản sửa trước cập nhật. AI hiểu phản hồi tự nhiên; không regex suy hài lòng, không hỏi câu feedback mẫu. Gate tạm bắt buộc user_confirmation đã bỏ; FAQ schema2 cũ vẫn phải qua kiểm chứng hiện hành, không sửa/migrate DB thật. Data v4 chỉ đọc; dừng trước17.
- **Lỗi/vấn đề còn tồn tại:** chưa kiểm live các API feedback/session/evidence mới;24test là providers giả lập. Giữ giới hạn schema/shortlist lexical12/validator writer, không tuyên bố AI hiểu mọi cách nói hoặc đọc toàn corpus. Tắt cưỡng bức không bảo đảm commit ứng viên RAM. Các group/offline/live artifact cũ là lịch sử trước sửa này, chỉ final suites/feedback log cập nhật lần này.
- **Bước tiếp theo cần làm:** /quit CLI cũ rồi chạy .\run.ps1 -Mode live --trace; kiểm feedback_review/revision_context và sự kiện close trong JSON. Log nguyên nhân/cách xử lý/test thật tại description/16_feedback_faq.md. Không làm17.

## chat_cli_lab — AI đánh giá câu hỏi/chứng cứ và phần liên quan (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** theo yêu cầu người dùng, AI xác định đoạn liên quan khi thiếu đáp án trực tiếp; ghi rõ giới hạn, không bịa. Sửa log chống cháy liệt kê19xe và “1 đống” thành tiền. Chưa làm17.
- **Việc đã hoàn thành:** đọc trạng thái/code/Data chỉ đọc; test đầu4test có5failure records tái hiện3 lỗi (đống→đồng, planner bỏ topic, cắt mất giới hạn đoạn RAG). Nối AI assessment chọn status/ID vào runtime, gate topic bỏ sót, giữ nguyên đoạn RAG, parse currency trước bỏ dấu, giải thích nối tiếp dùng câu trước, lưu trace/JSON.21test mới và test cuối đã đạt.
- **Việc đang làm:** không còn test/API chạy; đã hoàn tất kiểm và ghi log, chờ người dùng chạy lại CLI.
- **File đã sửa/tạo:** evidence_review.py, providers.py, planner.py, parse.py, data_source.py, logic.py, session_context.py, executor.py, main.py, json_data.py, evaluation16.py, tests/test_evidence_relevance.py, acceptance/checks.py, WORK_STATUS.md, README, DATA_CONTRACT, AGENT, EVALUATION16_REPORT và description/16_evidence_relevance.md cùng log/artifacts16.
- **Quyết định quan trọng:** AI phân tích câu gốc + ngữ cảnh + bundle + ứng viên; chỉ trả status/ID, code lấy text/source từ Data. Đoạn liên quan không ghi FAQ hoặc được coi là fact trả lời trực tiếp. AI assessment là lượt API riêng, chưa đo live mới.
- **Lỗi/vấn đề còn tồn tại:** chưa gọi API mới cho ca người dùng; model accuracy/latency/cost của bước review chưa đo. Retrieval là shortlist từ khóa tối đa12đoạn, không khẳng định bao phủ cả corpus. Một số test cũ còn dùng compatibility không review;21test mới kiểm pipeline/review bằng providers giả lập. Offline baseline14/15 lịch sử còn giữ nguyên nhãn.
- **Bước tiếp theo cần làm:** /quit CLI cũ, chạy lại .\run.ps1 -Mode live --trace. Xem evidence_review trong trace/JSON phiên; phần liên quan phải có nhãn giới hạn và source, không saveFAQ. Chưa làm17.
- **Kiểm cuối/log:**25/25file riêng,259/259tests,62/62acceptance,0failure/error;holdout02 4/4,regression8/8. Nhóm mới21/21 đạt. Sửa checker acceptance cho câu nguồn phủ định “không phải bằng chứng chống cháy100%”, vẫn chặn khẳng định thêm; không đổi golden/baseline. Log nguyên nhân/cách xử lý/tự phản biện: description/16_evidence_relevance.md; README/DATA_CONTRACT/AGENT/report cập nhật.

## chat_cli_lab — sửa ngữ cảnh và xuất JSON theo yêu cầu (2026-10-11, hoàn tất)

- **Mục tiêu hiện tại:** hiểu câu ngân sách nối tiếp/xác nhận vai trò tiền/bước tiếp theo; xuất JSON FAQ và lịch sử + trạng thái phiên. Chưa thực hiện phần17.
- **Việc đã hoàn thành:** đọc trạng thái/code; user chọn chỉ JSON, lịch sử từng lượt và trạng thái mới nhất. Thêm session_context, last_outcome/pending trong session view, xác nhận budget_role, file JSON bên SQLite và journal riêng từng phiên CLI. 10 test mới đầu tiên đạt. Test chung đầu227 có1 hồi quy raw_span ở “Nếu lên”; đã sửa, nhóm ngân sách16/16 đạt lại.
- **Việc đang làm:** không còn test/API chạy; đã bàn giao, chờ người dùng thử lại CLI mới.
- **File đã sửa/tạo:** session_context.py, json_data.py, logic.py, clarification.py, executor.py, providers.py, storage.py, main.py, tests/test_context_data.py, WORK_STATUS.md.
- **Quyết định quan trọng:** tiền nối tiếp chỉ thay ngân sách đã xác nhận trong ngữ cảnh recommend; tiền vai trò khác không thay budget. Data v4 chỉ đọc. JSON phiên là bản xuất để kiểm tra, không nạp lại hoặc dùng làm FAQ. FAQ JSON xuất từ SQLite đã commit. Không gửi thông tin cá nhân mới tới API live.
- **Lỗi/vấn đề còn tồn tại:** chưa kiểm live model thực cho câu mới; không tuyên bố hiểu ngôn ngữ tự do tổng quát. Baseline offline lịch sử14/15; holdout02 4/4, regression8/8. Live5/5 trong artifact là lượt trước sửa mới này.
- **Bước tiếp theo cần làm:** thoát CLI cũ, chạy lại .\run.ps1 -Mode live --trace. Xem state/faq.json và state/sessions/session_<id>.json theo đường dẫn CLI in. Part17 chưa triển khai.
- **Kiểm cuối và log bổ sung:** 21 test mới đạt; 24/24 file riêng; suite238/238, acceptance62/62,0failure/error sau code cuối. Sửa cả đổi amount chưa xác nhận, chuyển chủ đề, lọc model/battery, snapshot pending không bị mutation, tránh JSON export đè DB tùy chọn .json. Log nguyên nhân/cách xử lý: chat_cli_lab/description/16_context_and_json.md. README, DATA_CONTRACT, AGENT và artifacts test cập nhật.

## chat_cli_lab — sửa hai ca CLI người dùng báo (2026-10-11)

- **Mục tiêu hiện tại:** sửa “chào” bị out_of_scope và “tôi là shiper” tự kích hoạt recommend trong code mới; kiểm lại toàn bộ phần16, chưa làm17.
- **Việc đã hoàn thành:** tái hiện bằng current planner fixtures: ban đầu6test (lúc đầu5test,10failure subrecords); thêm typed session guard cho greeting/profile đầy đủ, vẫn Jev mỗi lượt; lưu nghề/sinh viên/học sinh vào RAM, không planner/writer/FAQ cho các lượt thuần. Câu ghép chào + giá hoặc nghề + gợi ý vẫn đi planner. Bỏ selection header khi bundle không có fact; bỏ pending cho câu hỏi mở sau profile để lượt ngân sách tiếp không bị nuốt. Sáu hồi quy mới6/6 đạt; kiểm riêng23file đạt, fullsuite217/217, acceptance62/62; offline frozenbaseline14/15,holdout4/4,regression8/8.
- **Việc đang làm:** hoàn tất kiểm cuối và bàn giao; không có test/API đang chạy. Người dùng cần thoát CLI cũ và chạy lại để nạp code mới.
- **File đã sửa/tạo:** session_turns.py, logic.py, clarification.py, tests/test_session_turns.py, evaluation16.py; report/status/log16, README.md, DATA_CONTRACT.md, AGENT.md, spec/task16; description/16_groups_recheck.json/txt,16_tests_final.json/txt,16_acceptance_final.json/txt,16_offline_evaluation.json,16_metrics.json sinh lại.
- **Quyết định quan trọng:** full match những câu xã giao/hồ sơ rõ; không regex bắt mọi câu có chữ chào hoặc shipper để che câu hỏi. Guard là nhánh session riêng ngoài schema catalog, không thêmoperation mới hay lách gatefact. Chỉ dùng typed slots đãparse; không tự suy ngân sách hoặc phù hợp nghề. Nhánh session có reason verified_greeting_only/verified_profile_only trong trace. Các ca mới kiểm providers giả lập, không gửi nghề người dùng lên API để test. Live5publicbaseline trước đó giữ nguyên artifact và giới hạn, chưa có lượt live mới cho6hồi quy này.
- **Lỗi/vấn đề còn tồn tại:** không còn failure/error trong nhóm mới hoặc suite cuối. Mẫu ngôn ngữ tự do chưa phải coverage tổng quát; nếu câu không khớp guard thì planner tiếp tục xử lý. HashFAQthật hiện tại e56883df3c71b57a82b2d8beb46e1bbef21a41a40fa9856e80a6fce3fba5be9f đã khác mốc trước người dùng chạy CLI; không tuyên bố khớp hash15. Tests baseline xác minh read-only before/after trong mỗi lượt, tất cả FAQtest riêng. Datafingerprint không đổi. Invoice/holdout độc lập chưa có.
- **Bước tiếp theo cần làm:** người dùng /quit và chạy lại .\run.ps1 -Mode live --trace để kiểm chào→shipper→ngân sách/gợi ý. Tiếp tục sửa nếu có log lỗi mới; chưa triển khai17.

## chat_cli_lab — phần 16 (2026-10-11, đã sửa từng nhóm và đạt kiểm thử; dừng trước 17)

- **Mục tiêu hiện tại:** hoàn tất đánh giá code mới theo từng nhóm, sửa lỗi rồi test lại; bàn giao phần16, chưa triển khai17.
- **Việc đã hoàn thành:** chạy riêng22file theo thứ tự phần01–16 và compatibility/acceptance, tất cả đạt; chạy chung cuối211/211 tests +62/62 acceptance,0failure/error. Livebaseline công khai5/5ca,7lượt,17API thành công (7Jev/5planner/5writer), writer applied5/5. Regression tựsoạn8/8, holdout02 4/4. Sửa3lỗi runtime: pending nuốt câu hỏi mới; conflicting purchase budgets đi executor trước guard; executor mới không giữ tuổi/sinh viên/nghề. Sửa promptwriter khớp giới hạn validator; cập nhật fixture canonical/adapter/schema2 theo pipeline mới. Thêm3regression mới và nâng negative writer test để chắc chắn gọi compose_grounded. Đã giữ kết quả đỏ gốc dưới tên before_recheck, không sửa artifacts cũ.
- **Việc đang làm:** đã hoàn tất lượt kiểm cuối, không có test hoặc API đang chạy.
- **File đã sửa/tạo:** logic.py, clarification.py, providers.py, evaluation16.py; tests/fixtures_pipeline.py, tests/test_grounded_writer.py, test_answer_validation.py, test_composition.py, test_evidence_executor.py, test_faq_candidates.py, test_faq_hit.py, test_routing.py, test_queryframe_planner.py, test_flow.py, test_clarification_session.py, test_budget_recommendation.py, test_baseline.py; acceptance/test_invariants.py; EVALUATION16_REPORT.md, README.md, AGENT.md, spec/task/description16 và description/16_groups_recheck.json/txt, final measurement artifacts; WORK_STATUS.md. Các sửa parser/FAQthreshold từ lượt trước giữ nguyên.
- **Quyết định quan trọng:** giữ gate nguồn/TTL/condition/replay/word order; không nới validator cho writer. FAQpositive seed qua pipeline schema2 có nguồn thật. Retrievalfixture tổng hợp chỉ kiểm shortlist lexical, không chứng minh eligiblehit. Giữ frozenbaseline02 để so lịch sử; cùng FAQrepeat đã kiểm controlled/live. Phần16 đạt tập kiểm đã đo, không khẳng định productionaccuracy/calibration độc lập. User đã cho phép rõ đích API OpenRouter Jev và api.vilao.ai planner/writer; không gửi tập thu nhập tựsoạn.
- **Lỗi/vấn đề còn tồn tại:** không còn failure/error trong22nhóm, suite hay acceptance cuối. Frozenbaseline02 offline14/15 do1expectation FAQwrite cũ; không đổi nhãn để che kết quả. Một số flow/acceptance vẫn kiểm compatibility offline/interpret, nhóm07–15 và positiveFAQ mới kiểm QueryFrame/EvidenceBundle/compose_grounded. Tập mới đã thành regression; không có holdout bên ngoài. Invoice tổng chưa biết; latency7lượt nhỏ (p50 4.6093s,p95 7.0383s), không đặt SLA. FAQthật hash và Datafingerprint không đổi.
- **Bước tiếp theo cần làm:** chờ yêu cầu phần17. Đọc log16/report/status, tiếp tục dọn code/tài liệu theo scope17 khi được yêu cầu; không chạy lại live ngoài payload/đích đã được phép.

## chat_cli_lab — phần15 (2026-10-11, hoàn thành; dừng trước16)

- **Mục tiêu hiện tại:** kiểm kê chỉ đọc FAQ cũ, giữ bản ghi gốc, chặn hit legacy; test riêng.
- **Việc đã hoàn thành:** auditor read-only và report từng mục không xuất raw/PII. DB thật10 hàng, cả10 blocked_legacy:10 thiếu metadata,6 thiếu/nguồn sai,1 private/parameterized; hash file không đổi. Chặn candidate/hit schema0/1 và legacy bridge; nhãn view phân biệt legacy/schema2 còn cần gate; bỏ auto prune khi mở/save. Test đầu3/6 (lỗi đóng SQLite và scope canonical), sửa6/6; test cuối **9/9 OK**. Log/report ở description15.
- **Việc đang làm:** đã bàn giao phần15, không còn test chạy.
- **File đã sửa/tạo:** WORK_STATUS.md; chat_cli_lab/legacy_faq.py, storage.py, faq_hit.py, logic.py, tests/test_legacy_faq.py, README.md, DATA_CONTRACT.md, AGENT.md, spec/15_legacy_faq.md, task/15_legacy_faq.md, description/15_legacy_faq.md, description/15_legacy_faq_inventory.json.
- **Quyết định quan trọng:** không tự chuyển/nâng trust version legacy; chỉ reverify qua pipeline mới mới tạo schema2 riêng. DB/view gốc thật không sửa. Mở DB runtime chỉ thêm cột default0, giữ bản ghi; prune chỉ explicit.
- **Lỗi/vấn đề còn tồn tại:** chưa migrate legacy vì thiếu proof/frame/conditions; audit schema2 eligibility chỉ scope lưu, hit thực còn phải Jev + current query gate. Test chung/live/acceptance chưa chạy; test cũ tin schema1/auto prune cần nâng khi test chung. View thật lịch sử không chứng minh hit hiện tại.
- **Bước tiếp theo cần làm:** chờ yêu cầu phần16; test chung để lượt sau.

## chat_cli_lab — phần14 (2026-10-11, hoàn thành; dừng trước15)

- **Mục tiêu hiện tại:** FAQ schema2 chỉ lưu grounded public đã kiểm; TTL30 ngày và view từ SQLite; test riêng.
- **Việc đã hoàn thành:** public key2 từ frame/bundle/answerparts/fingerprint; save sau writer13 pass, revalidate trước ghi; hit kiểm slot/semantic/hash và replay executor/nguồn hiện tại. Không lưu profile/pending/rejected/no_evidence. Test đầu 7/9 (2 lỗi fixture), sửa 9/9; mở rộng 12/13 phát hiện metadata nguồn đổi vẫn hit, sửa. Test cuối sau kiểm source trước save **13/13 OK**, Data v4 fingerprint không đổi; log `chat_cli_lab/description/14_faq_storage.md`.
- **Việc đang làm:** đã bàn giao phần14, không còn test chạy.
- **File đã sửa/tạo:** WORK_STATUS.md; chat_cli_lab/public_faq.py, storage.py, faq_hit.py, logic.py, composition.py, tests/test_faq_storage.py, DATA_CONTRACT.md, AGENT.md, spec/14_faq_storage.md, task/14_faq_storage.md, description/14_faq_storage.md.
- **Quyết định quan trọng:** FAQ mới chỉ đường QueryFrame + writer đã kiểm; legacy/offline không tạo hàng schema1 mới; dữ liệu cũ chưa migrate/audit trước15. Mở mẫu canonical USB public để kiểm ví dụ task.
- **Lỗi/vấn đề còn tồn tại:** admission bảo thủ chỉ lookup có canonical reference (giá gồm pin/tốc độ/USB), unit không condition, các dạng khác trả lời nhưng không lưu. Test chung/live/acceptance chưa chạy; fixture cũ kỳ vọng save legacy hoặc FAQ=0 cần cập nhật khi test chung.
- **Bước tiếp theo cần làm:** chờ yêu cầu phần15 kiểm FAQ cũ; test chung để lượt sau.

## chat_cli_lab — phần 13 (2026-10-11, hoàn thành; dừng trước phần 14)

- **Mục tiêu hiện tại:** kiểm proposal/canonical/citation trước hiển thị; chỉ test riêng.
- **Việc đã hoàn thành:** validator chặn sửa số/xe/đơn vị/phủ định/điều kiện/thứ tự/trộn nguồn; code citation kiểm registry và metadata. Canonical chỉ mẫu public đã kiểm hoặc null; runtime áp dụng atomic khi pass, fallback và reason khi fail. Test đầu 9/9, mở rộng 13/13, sau siết legacy/metadata test cuối **14/14 OK**. Fingerprint Data v4 không đổi. Log tại `chat_cli_lab/description/13_answer_validation.md`.
- **Việc đang làm:** đã bàn giao phần 13, không còn test chạy.
- **File đã sửa/tạo:** WORK_STATUS.md; chat_cli_lab/composition.py, logic.py, providers.py, tests/test_answer_validation.py, DATA_CONTRACT.md, AGENT.md, spec/13_answer_validation.md, task/13_answer_validation.md, description/13_answer_validation.md.
- **Quyết định quan trọng:** bảo toàn nội dung theo thứ tự và quan hệ, chỉ cho lời dẫn đã định/khác whitespace/case; không tin bag-of-words. Proposal không tự gắn nguồn. Chưa ghi FAQ trên đường QueryFrame, dành phần14.
- **Lỗi/vấn đề còn tồn tại:** diễn đạt tự do bị hạn chế; canonical mới hỗ trợ lookup giá gồm pin và tốc độ không condition, các ca khác phải null. Test chung/live/acceptance chưa chạy; test phần12 cũ có expectation pending_part_13 là trạng thái lịch sử, cần nâng khi test chung.
- **Bước tiếp theo cần làm:** chờ yêu cầu phần14, test chung để lượt sau.

## chat_cli_lab — phần 12 (2026-10-11, hoàn thành; dừng trước phần 13)

- **Mục tiêu hiện tại:** writer nhận QueryFrame/EvidenceBundle, đề xuất canonical_question và answer_parts; chỉ test riêng.
- **Việc đã hoàn thành:** thêm grounded_writer request/shape parser, compose_grounded và nối runtime QueryFrame, giữ proposal/usage/trace riêng. Test đầu 8/8; tự phản biện và bổ sung needs_info/multi/partial/isolation/offline; test riêng cuối **11/11 OK**, fingerprint Data v4 không đổi. Log tại `chat_cli_lab/description/12_grounded_writer.md`.
- **Việc đang làm:** đã bàn giao phần 12, không còn test chạy.
- **File đã sửa/tạo:** WORK_STATUS.md; chat_cli_lab/grounded_writer.py, providers.py, logic.py, tests/test_grounded_writer.py, DATA_CONTRACT.md, AGENT.md, spec/12_grounded_writer.md, task/12_grounded_writer.md, description/12_grounded_writer.md.
- **Quyết định quan trọng:** proposal chưa được chấp nhận trước bộ kiểm phần 13; writer.applied=false, acceptance=pending_part_13. Giữ lời đáp/citation từ code. Không gửi raw câu/hồ sơ/lịch sử/source docs vào grounded writer; chỉ frame rút gọn/bundle/parts cần thiết. Không ghi proposal vào FAQ.
- **Lỗi/vấn đề còn tồn tại:** chưa test live/chung/acceptance. Validator semantic/canonical mới thuộc phần 13. Đường legacy interpret/compose còn dùng guard cũ; fixture planner cũ cần nâng interface khi test chung. Thu nhập/trả góp part11 vẫn code guard, không gọi writer.
- **Bước tiếp theo cần làm:** chờ yêu cầu phần 13 để kiểm và áp dụng proposal; test chung để lượt sau.

## chat_cli_lab — phần 11 (2026-10-11, hoàn thành; dừng trước phần 12)

- **Mục tiêu hiện tại:** trả góp chỉ tính từ điều khoản đủ nguồn/còn hiệu lực; test riêng, dừng trước phần 12.
- **Việc đã hoàn thành:** kiểm kê Data v4; thêm installment policy, giữ thu nhập/trả trước/mức góp/kỳ hạn riêng; hỏi bổ sung trong RAM; không ghi FAQ cá nhân. Test đầu 10/10, mở rộng 13/14 phát hiện chuyển trả thẳng bị pending giữ lại; sửa và test cuối **14/14 OK**, fingerprint Data v4 không đổi. Log nguyên nhân/cách xử lý tại `chat_cli_lab/description/11_installment_policy.md`.
- **Việc đang làm:** đã bàn giao phần 11; không còn test chạy.
- **File đã sửa/tạo:** WORK_STATUS.md; chat_cli_lab/installment.py, parse.py, logic.py, clarification.py, tests/test_installment_policy.py, DATA_CONTRACT.md, AGENT.md, spec/11_installment_policy.md, task/11_installment_policy.md, description/11_installment_policy.md.
- **Quyết định quan trọng:** ưu đãi hỗ trợ lãi không phải lãi hợp đồng; không sửa Data v4 hoặc tạo điều khoản giả production. Chỉ hỗ trợ phép chia gốc đều không lãi/không phí có nguồn, đã kiểm bằng fixture tổng hợp. Guard tài chính chạy bằng code, không writer/API/FAQ cá nhân.
- **Lỗi/vấn đề còn tồn tại:** Data v4 không có bộ điều khoản đầy đủ nên không tính production. Công thức lãi/phí khác chưa hỗ trợ; test chung/acceptance/live chưa chạy theo phạm vi test riêng.
- **Bước tiếp theo cần làm:** chờ yêu cầu phần 12; test chung để lượt sau.

## chat_cli_lab — phần 10 (2026-10-11, hoàn thành; dừng trước phần 11)

- **Mục tiêu hiện tại:** gợi ý theo ngân sách tối đa hợp lệ, giá gồm pin, không FAQ theo tiền; test riêng và dừng trước phần 11.
- **Việc đã hoàn thành:** đọc trạng thái/tài liệu/code; thêm policy trần mua và budget_prices, nối recommend EvidenceBundle, đường offline cùng bộ lọc; chỉ giá gồm pin có nguồn trong trần, không dùng lương/trả trước làm ngân sách. Test đầu 11/12 phát hiện pending offline; sửa và tự phản biện vùng/context/số pin/trần/FAQ. Test riêng cuối **15/15 OK**, fingerprint Data v4 không đổi; log nguyên nhân/cách xử lý tại `chat_cli_lab/description/10_budget_recommendation.md`.
- **Việc đang làm:** đã bàn giao phần 10; không còn test đang chạy.
- **File đã sửa/tạo:** `WORK_STATUS.md`, `chat_cli_lab/budget.py`, `data_source.py`, `executor.py`, `logic.py`, `clarification.py`, `tests/test_budget_recommendation.py`, `DATA_CONTRACT.md`, `spec/10_budget_recommendation.md`, `task/10_budget_recommendation.md`, `description/10_budget_recommendation.md`, `AGENT.md`.
- **Quyết định quan trọng:** thu nhập/trả góp không thành ngân sách; test chung để sau theo yêu cầu trước.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy test chung/acceptance/live phần 10; fixture cũ cần đối chiếu chính sách mới lúc test chung. Danh sách theo giá có giới hạn số mục, chưa đánh giá quãng đường/nhu cầu khác. Trả góp chưa triển khai phần 11.
- **Bước tiếp theo cần làm:** chờ yêu cầu phần 11; test chung để lượt sau.

## chat_cli_lab — phần 09 (2026-10-11, hoàn thành; dừng trước phần 10)

- **Mục tiêu hiện tại:** executor QueryFrame → EvidenceBundle có nguồn/đúng điều kiện; test riêng, dừng trước phần 10.
- **Việc đã hoàn thành:** đọc trạng thái/tài liệu/code; thêm executor lookup/list/filter/compare/explain và nối runtime, EvidenceBundle kiểm hợp đồng trước writer. Test đầu 12/12; tự phản biện bổ sung duration/filter catalog/cấu hình pin/protocol range/applicability policy; test riêng cuối **20/20 OK**. Data v4 hash toàn cây không đổi trong test. Log nguyên nhân/cách xử lý ở `chat_cli_lab/description/09_evidence_executor.md`.
- **Việc đang làm:** đã bàn giao phần 09; không còn test đang chạy.
- **File đã sửa/tạo:** `WORK_STATUS.md`, `chat_cli_lab/executor.py`, `logic.py`, `tests/test_evidence_executor.py`, `tests/test_queryframe_planner.py`, `tests/test_clarification_session.py`, `DATA_CONTRACT.md`, `spec/09_evidence_executor.md`, `task/09_evidence_executor.md`, `description/09_evidence_executor.md`, `AGENT.md`.
- **Quyết định quan trọng:** recommend/trả góp dành phần 10/11 theo task 09; test chung để sau theo yêu cầu người dùng.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy test chung/acceptance/live phần 09; fixture speed phần 07/08 đã cập nhật kỳ vọng nhưng chưa chạy suite cũ. Đường offline/interpret fixture còn backend cũ; executor mới chưa ghi FAQ. Recommend/trả góp mới và writer nhận toàn bundle thuộc phần sau. Executor chặn suy AC từ sạc thường.
- **Bước tiếp theo cần làm:** chờ yêu cầu phần 10; test chung chạy gộp ở lượt sau.

## chat_cli_lab — phần 08 (2026-10-11, hoàn thành; dừng trước phần 09)

- **Mục tiêu hiện tại:** giữ câu chờ làm rõ trong phiên, kiểm lại câu bổ sung; chỉ test riêng theo yêu cầu người dùng.
- **Việc đã hoàn thành:** đọc trạng thái/code/tài liệu; triển khai pending trong RAM, TTL/reset/hủy/câu mới, ghép lời bổ sung và revalidate, chặn hit/ghi/thay FAQ từ lượt pending. Test đầu 7/8, sửa adapter trả góp; test tiếp 9/10, sửa regex nhầm ngân sách với sạc. Tự phản biện bổ sung frame sai/offline/privacy. Test riêng cuối **12/12 OK**; log nguyên nhân/cách xử lý ở `chat_cli_lab/description/08_clarification_session.md`.
- **Việc đang làm:** đã bàn giao phần 08, không còn test đang chạy.
- **File đã sửa/tạo:** `WORK_STATUS.md`, `chat_cli_lab/clarification.py`, `logic.py`, `planner.py`, `tests/test_clarification_session.py`, `DATA_CONTRACT.md`, `spec/08_clarification_session.md`, `task/08_clarification_session.md`, `description/08_clarification_session.md`, `AGENT.md`.
- **Quyết định quan trọng:** test riêng bằng fixture và SQLite tách biệt; test chung để lượt sau theo yêu cầu người dùng. Pending chỉ trong RAM; TTL 600 giây, hai đáp án không phù hợp làm hết hiệu lực.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy test chung/acceptance hoặc live phần 08; cách nhận lời bổ sung bảo thủ có thể yêu cầu câu đầy đủ. Executor tốc độ thuộc phần 09.
- **Bước tiếp theo cần làm:** chờ yêu cầu phần 09; test chung có thể chạy gộp ở lượt sau.

## chat_cli_lab — phần 07 QueryFrame planner (2026-10-11, hoàn thành; dừng trước phần 08)

- **Mục tiêu hiện tại:** đã hoàn thành riêng `07_queryframe_planner`: AI tạo QueryFrame khi FAQ miss, code kiểm cấu trúc, entity, số/đơn vị/vai trò tiền/phủ định rồi mới cho xử lý tiếp; dừng trước phần 08.
- **Việc đã hoàn thành:** đọc trạng thái phần 06 trước, kiểm AGENT/spec/task/description phần 07, Task 5 trong kế hoạch, flowchart, hợp đồng QueryFrame và code runtime. Đã nối `WriterClient.plan()` vào đường live sau FAQ miss, kiểm frame bằng schema và slot độc lập, xử lý điều kiện số/đơn vị/vai trò tiền/điều kiện dạng chữ, ngăn entity hoặc fact tự tạo, chuyển tạm frame hợp lệ sang backend cũ. Tự phản biện và sửa lỗi prompt, vai trò tiền, condition dạng chữ, điều kiện bỏ sót và bridge gộp điều kiện. Test cuối riêng phần 07 **15/15**, CLI chung **96/96**, acceptance **62/62**. Live end-to-end với đúng 5 câu tổng hợp baseline đã được phép: **5/5** frame hợp lệ và route đúng kỳ vọng; Jev/compose giả lập, chỉ planner gọi API thật, FAQ `:memory:`. Log nguyên nhân/cách xử lý tại `chat_cli_lab/description/07_queryframe_planner.md`.
- **Việc đang làm:** không còn việc phần 07 đang chạy; đã dừng trước phần 08.
- **File đã sửa/tạo:** `WORK_STATUS.md`, `chat_cli_lab/planner.py`, `providers.py`, `contract.py`, `parse.py`, `logic.py`, `tests/test_queryframe_planner.py`, `tests/test_contract.py`, `tests/test_composition.py`, `DATA_CONTRACT.md`, `spec/07_queryframe_planner.md`, `task/07_queryframe_planner.md`, `description/07_queryframe_planner.md`, `AGENT.md`.
- **Quyết định quan trọng:** không triển khai pending session của phần 08 hoặc executor QueryFrame/EvidenceBundle phần sau; giữ Data v4 chỉ đọc, FAQ test `:memory:` và fixture legacy để kiểm hồi quy. Bộ kiểm duyệt tự động chặn lượt live đầu vì catalog/slot chưa nằm trong quyền đã nêu; người dùng đã cho phép đúng payload trước khi chạy lại.
- **Lỗi/vấn đề còn tồn tại:** live chưa kiểm Jev và compose thật trong cùng lượt; 5 ca baseline không đo độ đúng tổng quát của planner. Pending clarification thuộc phần 08; executor QueryFrame/EvidenceBundle thuộc phần sau.
- **Bước tiếp theo cần làm:** chờ yêu cầu làm riêng phần 08; đọc lại trạng thái/code trước khi tiếp tục.

## chat_cli_lab — phần 06 định tuyến (2026-10-11, hoàn thành; dừng trước phần 07)

- **Mục tiêu hiện tại:** đã hoàn thành riêng `06_routing`: FAQ hit hợp lệ trả cache, FAQ miss và unrelated rõ trả phạm vi hỗ trợ, còn related/uncertain/Jev lỗi chuyển backend AI hiện có; dừng trước phần 07.
- **Việc đã hoàn thành:** đọc trạng thái/code/spec/task/kế hoạch; triển khai router có reason/trace và test 8 nhánh. Sau tự phản biện đã thêm slot hồ sơ vào guard tránh từ chối nhầm. Test cuối riêng 8/8, CLI 80/80, acceptance 62/62; `git diff --check` exit 0. Đo live Jev trên đúng 8 câu tổng hợp baseline: 0/7 câu liên quan bị từ chối, 1/1 câu thời tiết vào ngoài phạm vi; so với mẫu trước phần 06 vẫn 0/7. Log lệnh, nguyên nhân và cách xử lý tại `chat_cli_lab/description/06_routing.md`.
- **Việc đang làm:** không còn việc đang chạy; đã dừng tại ranh giới phần 07.
- **File đã sửa/tạo:** `WORK_STATUS.md`, `chat_cli_lab/logic.py`, `main.py`, `tests/test_routing.py`, `description/06_routing.md`, `spec/06_routing.md`, `task/06_routing.md`, `AGENT.md`.
- **Quyết định quan trọng:** giữ backend trả lời cũ sau nhánh AI; Data v4 chỉ đọc, FAQ test dùng `:memory:`, không triển khai QueryFrame phần 07.
- **Lỗi/vấn đề còn tồn tại:** ngưỡng 0,8 và guard chỉ được kiểm trên mẫu nhỏ; Jev unrelated sai nhưng confidence cao với câu không có tín hiệu miền vẫn có thể gây từ chối nhầm. Đường AI còn dùng backend cũ theo phạm vi phần 06.
- **Bước tiếp theo cần làm:** khi người dùng yêu cầu, đọc trạng thái/code rồi thực hiện riêng phần 07; chưa triển khai QueryFrame.

## chat_cli_lab — phần 05 kiểm FAQ hit (2026-10-11, hoàn thành; dừng trước phần 06)

- **Mục tiêu hiện tại:** đã hoàn thành riêng `05_faq_hit_validation`: kiểm quyết định Jev, điều kiện hỏi, trạng thái/nguồn/TTL/fingerprint trước khi dùng cache; dừng trước phần 06.
- **Việc đã hoàn thành:** thêm version/điều kiện/hash cho FAQ, validator fail closed và đường hit bỏ qua writer; chuyển assertion cũ, đối chiếu spec/task và tự phản biện. Test cuối riêng 10/10, CLI 72/72, acceptance 62/62 OK; `git diff --check` exit 0. Jev live trên hai câu tổng hợp baseline chọn `c0` 0,94 cho cùng điều kiện và `none` 0,86 cho điều kiện đổi; một lượt live end-to-end với FAQ `:memory:` trả `faq_hit`, validation valid, confidence 0,96, writer 0 call. Chi tiết ở `chat_cli_lab/description/05_faq_hit_validation.md`.
- **Việc đang làm:** không còn việc đang chạy; đã dừng tại ranh giới phần 06.
- **File đã sửa/tạo:** `chat_cli_lab/storage.py`, `logic.py`, `faq_hit.py`, `providers.py`, `tests/test_faq_hit.py`, `tests/test_jev_decision.py`, `tests/test_flow.py`, `tests/test_composition.py`, `DATA_CONTRACT.md`, `spec/05_faq_hit_validation.md`, `task/05_faq_hit_validation.md`, `description/05_faq_hit_validation.md`, `AGENT.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** chỉ live hit khi Jev chọn FAQ đủ tin cậy và code kiểm điều kiện/nguồn; mục FAQ cũ mặc định invalid, nhánh miss dùng writer cũ; Data v4 và FAQ thật không dùng làm fixture.
- **Lỗi/vấn đề còn tồn tại:** ngưỡng FAQ live 0,8 mới có mẫu quan sát nhỏ, chưa hiệu chuẩn trên tập lớn; metadata FAQ chưa mang ngày hiệu lực từng fact nếu tự hết hạn dù fingerprint file không đổi.
- **Bước tiếp theo cần làm:** khi người dùng yêu cầu, đọc trạng thái/code rồi thực hiện riêng `06_routing`; chưa dùng nhãn unrelated để chặn.

## chat_cli_lab — phần 04 Jev quyết định FAQ (2026-10-11, hoàn thành; dừng trước phần 05)

- **Mục tiêu hiện tại:** đã hoàn thành riêng `04_jev_decision`, đổi Jev sang chọn FAQ/none và mức liên quan, kiểm hợp đồng, test riêng/chung; dừng trước phần 05.
- **Việc đã hoàn thành:** thay yêu cầu Jev bằng relevance/selected_key, nối validator runtime, trace kết quả gốc và fallback uncertain; chuyển fixture cũ và ghi log đối chiếu/tự phản biện. Test cuối riêng 6/6, CLI chung 61/61, acceptance 62/62 đều OK; `git diff --check` exit 0. Jev live trên 8 câu tổng hợp baseline: 7 câu liên quan có 0 nhãn unrelated, câu thời tiết nhận unrelated; một câu thu nhập nhận uncertain. Chi tiết ở `chat_cli_lab/description/04_jev_decision.md`.
- **Việc đang làm:** không còn việc đang chạy; đã dừng tại ranh giới phần 05.
- **File đã sửa/tạo:** `chat_cli_lab/providers.py`, `logic.py`, `main.py`, `baseline_runner.py`, `live_baseline_runner.py`, `LOGIC_AND_JEV.md`, các test/fixture liên quan, `tests/test_jev_decision.py`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** phần 04 chưa chấp nhận FAQ hit; writer tạm diễn giải intent cho luồng cũ; Jev không phân loại intent. Data v4 và FAQ thật chỉ đọc.
- **Lỗi/vấn đề còn tồn tại:** tỷ lệ live chỉ trên 8 câu tổng hợp, chưa đủ để đặt nhãn unrelated làm cổng chặn; FAQ hit có kiểm điều kiện dành cho phần 05.
- **Bước tiếp theo cần làm:** khi người dùng yêu cầu, đọc trạng thái/code rồi thực hiện riêng `05_faq_hit_validation`; chưa bật live FAQ hit hoặc chặn theo nhãn unrelated.

## chat_cli_lab — phần 03 tìm FAQ ứng viên (2026-10-11, hoàn thành; dừng trước phần 04)

- **Mục tiêu hiện tại:** đã hoàn thành riêng `03_faq_candidates`: retrieval không phụ thuộc intent, shortlist có giới hạn và trace `no_candidate`, chỉ đề cử cho Jev; dừng trước phần 04.
- **Việc đã hoàn thành:** đọc trạng thái/spec/task/code; đổi `FAQStore.candidates()` bỏ lọc intent và giới hạn 80 FAQ gần nhất, chỉ lấy FAQ còn hạn/đúng fingerprint/không parameterized, loại câu chuẩn rỗng hoặc có PII nhận diện được. Shortlist mặc định 4 mục, có xếp hạng/trace, không đọc/trả answer. `logic.py` truyền câu gốc, ghi trace và vẫn gọi Jev khi rỗng. Test nhãn tổng hợp recall@4 = 10/10; test riêng 5/5, CLI 55/55, acceptance 62/62. FAQ thật kiểm chỉ đọc 10 mục, hash trước/sau bằng nhau; faq_view còn đọc được. Log chi tiết ở `chat_cli_lab/description/03_faq_candidates.md`.
- **Việc đang làm:** không còn việc đang chạy; đã dừng tại ranh giới phần 04.
- **File đã sửa/tạo:** sửa `chat_cli_lab/storage.py`, `logic.py`, `spec/03_faq_candidates.md`, `task/03_faq_candidates.md`, `description/03_faq_candidates.md`, `AGENT.md`, `WORK_STATUS.md`; tạo `chat_cli_lab/tests/test_faq_candidates.py`.
- **Quyết định quan trọng:** dùng FAQ `:memory:` để test; retrieval không trả nội dung `answer`, không tự quyết định hit; giữ DB/FAQ thật và Data v4 nguyên trạng, không gọi API live ở phần này.
- **Lỗi/vấn đề còn tồn tại:** recall@4 chỉ trên 10 câu tổng hợp, chưa đo trên tập diễn đạt rộng/DB lớn; cờ `parameterized` và bộ lọc PII hiện có không thay kiểm FAQ công khai/điều kiện ở phần sau.
- **Bước tiếp theo cần làm:** khi người dùng yêu cầu, đọc trạng thái/code rồi thực hiện riêng `04_jev_decision`; chưa đổi schema Jev hoặc chạy holdout.

## chat_cli_lab — hậu kiểm phần 01–02 bằng live (2026-10-11, đã dừng trước phần 03)

- **Mục tiêu hiện tại:** đã dùng API live chỉ với câu tổng hợp trong baseline để tìm và sửa các hành vi chưa đạt của phần 01–02, ghi rõ nguyên nhân/cách xử lý; dừng trước phần 03.
- **Việc đã hoàn thành:** trước sửa, 10 ca live có 2 đạt proxy/8 trượt và một ca đạt proxy nhưng đáp sai nghĩa. Đã sửa parse/logic theo trace: tách thu nhập và ngân sách, giữ chữ “sách”, giữ ngữ cảnh “Còn...”, hỏi rõ số có dấu, chặn phủ định mua và gợi ý mua khi thiếu ngân sách, xử lý trả góp/intent dư. Sau sửa: 15/15 proxy offline, 10/10 proxy live; test riêng baseline 5/5, test CLI 50/50, acceptance 62/62. 4 holdout chưa chạy. Báo cáo chi tiết và log trước/sau ở `chat_cli_lab/BASELINE_REPORT.md`, `chat_cli_lab/LIVE_BASELINE_REPORT.md`, `chat_cli_lab/description/02_baseline_cases.md`.
- **Việc đang làm:** không còn việc đang chạy; đã dừng tại ranh giới phần 03 theo yêu cầu.
- **File đã sửa/tạo:** sửa `chat_cli_lab/parse.py`, `offline_rules.py`, `logic.py`, `baseline_runner.py`, `tests/test_flow.py`, `tests/test_baseline.py`, `acceptance/golden_cases.py`, `AGENT.md`, `spec/02_baseline_cases.md`, `task/02_baseline_cases.md`, `description/02_baseline_cases.md`, `WORK_STATUS.md`; tạo `chat_cli_lab/live_baseline_runner.py`, `LIVE_BASELINE_REPORT.md`; tái tạo `BASELINE_REPORT.md`.
- **Quyết định quan trọng:** chỉ dùng FAQ `:memory:` cho live; giữ Data v4 và FAQ thật chỉ đọc; không in khóa; không gửi câu hỏi thực tế hoặc dữ liệu cá nhân thật.
- **Lỗi/vấn đề còn tồn tại:** proxy trên tập development và một lượt live không bảo đảm đúng cho câu mới; 4 holdout chưa chạy. Hợp đồng phần 01 là validator độc lập, chưa nối runtime theo phạm vi spec/01. Báo cáo trước sửa được tóm tắt trong nhật ký, còn hai report hiện tại là snapshot sau sửa.
- **Bước tiếp theo cần làm:** khi người dùng yêu cầu, đọc trạng thái/code rồi thực hiện riêng `03_faq_candidates`; không tự chạy holdout hoặc sửa FAQ thật.

## chat_cli_lab — phần 02 bộ ca và baseline (2026-10-11, hoàn thành)

- **Mục tiêu hiện tại:** hoàn thành riêng `02_baseline_cases` theo `chat_cli_lab/AGENT.md`; lập ca tiếng Việt độc lập và đo CLI hiện tại, test riêng rồi test chung, dừng trước phần 03.
- **Việc đã hoàn thành:** tạo 15 ca phát triển và 4 holdout; đo baseline offline/giả lập 21 lượt: 5 ca đạt kiểm tra proxy, 10 ca chưa đạt; FAQ thật 10 row, hash không đổi. Sau tự phản biện đã siết hai proxy. Test riêng 4/4, test CLI chung 49/49 và acceptance 62/62 đều OK. Báo cáo chi tiết ở `chat_cli_lab/BASELINE_REPORT.md` và nhật ký ở `description/02_baseline_cases.md`.
- **Việc đang làm:** đã bàn giao phần 02; dừng trước phần 03 theo `AGENT.md`.
- **File đã sửa/tạo:** `chat_cli_lab/baseline_cases.py`, `baseline_runner.py`, `tests/test_baseline.py`, `BASELINE_REPORT.md`, `AGENT.md` (dòng trạng thái), `spec/02_baseline_cases.md`, `task/02_baseline_cases.md`, `description/02_baseline_cases.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** các ca chạy với FAQ `:memory:`; Data v4 chỉ đọc; không gọi API thật hay dùng `.env`. Ca Jev chưa chắc nếu mô phỏng phải gắn nhãn mô phỏng; số đo live thật để trống.
- **Lỗi/vấn đề còn tồn tại:** 10 ca proxy hiện chưa đạt, gồm ngoài chủ đề, phủ định mua, số có dấu, vai trò thu nhập, trả góp, ngân sách, câu nối tiếp và liệt kê Evo; chưa đo API live/token/chi phí. Holdout chưa chạy để giữ độc lập. Hậu kiểm hash sau báo cáo bị khóa file bởi process khác; hash trước/sau trong chính lượt đo đã bằng nhau.
- **Bước tiếp theo cần làm:** khi người dùng yêu cầu, thực hiện riêng `03_faq_candidates`; không làm trước trong lượt này.

## chat_cli_lab — phần 01 hợp đồng dữ liệu (2026-10-11, hoàn thành)

- **Mục tiêu hiện tại:** hoàn thành riêng `01_data_contract` theo `chat_cli_lab/AGENT.md`; chốt cấu trúc và phép kiểm FAQDecision, QueryFrame, EvidenceBundle trước khi đổi runtime.
- **Việc đã hoàn thành:** đọc trạng thái, AGENT/spec/task/description, kế hoạch và code; tạo hợp đồng, validator độc lập và 7 test mới; đối chiếu spec/task, tự phản biện, chỉnh số có dấu và điều kiện chứng cứ có kiểu. Test cuối: 45/45 test CLI đạt; 6/6 block JSON parse được. Nhật ký chi tiết ở `chat_cli_lab/description/01_data_contract.md`.
- **Việc đang làm:** đã bàn giao phần 01; dừng trước phần 02 theo `AGENT.md`.
- **File đã sửa/tạo:** `chat_cli_lab/DATA_CONTRACT.md`, `contract.py`, `tests/test_contract.py`, `spec/01_data_contract.md`, `task/01_data_contract.md`, `description/01_data_contract.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** `data_v4` chỉ đọc; không sửa CLI trả lời, `.env` hay SQLite FAQ. QueryFrame phải khớp slot do code xác minh; EvidenceBundle chỉ nhận fact executor cấp; dữ liệu phiên không thành FAQ.
- **Lỗi/vấn đề còn tồn tại:** validator chưa nối runtime; chưa kiểm API live. Bộ trích slot/kiểm phủ định ngữ nghĩa và baseline thuộc các phần sau.
- **Bước tiếp theo cần làm:** khi người dùng yêu cầu, thực hiện riêng `02_baseline_cases`; không làm trước trong lượt này.

## CLI độc lập thử logic Jev/FAQ (2026-10-10)

- **Mục tiêu hiện tại:** tạo một folder CLI riêng trong P-148 để người dùng tự thử luồng Jev, FAQ tự tích lũy và trả lời có nguồn, chỉ đọc Data v4, chưa ghép vào app.
- **Việc đã hoàn thành:** tạo chat_cli_lab với hai chế độ offline/live, parser slot, bộ đọc Data v4, truy xuất chứng cứ, gợi ý xe sơ bộ, FAQ SQLite 30 ngày, phiên hội thoại trong RAM, wrapper PowerShell, README và 10 test. Offline chạy thật trên catalog 19 xe; kiểm tra hỏi nhiều ý, phủ định, thiếu chứng cứ an toàn, FAQ trùng, ngân sách động và hết hạn. Kiểm tra live bằng fake Jev/writer xác nhận Jev được gọi cả khi FAQ hit.
- **Việc đang làm:** đã bàn giao folder CLI để người dùng thử; chưa tích hợp app.
- **File đã sửa/tạo:** chat_cli_lab/ (mới), WORK_STATUS.md (cập nhật). Tài liệu docs/ai-chat-logic-proposal.md đã có từ lượt trước. Không sửa src/, frontend/ hoặc data_v4/.
- **Quyết định quan trọng:** CLI đọc ../data_v4 và ghi riêng state/faq.sqlite3; không lưu transcript, không gửi lead/đặt cọc; offline ghi nhãn mô phỏng Jev, live yêu cầu TypeSafe key và gọi Jev trước FAQ; model viết chỉ chọn các mệnh đề đã lấy từ Data v4; dữ liệu thiếu không thành câu khẳng định.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy API live vì chưa có TYPESAFE_API_KEY trong môi trường; khả năng tương thích endpoint model riêng chưa được xác minh. Bộ luật offline/RAG từ khóa có giới hạn với câu hỏi phức tạp; giá theo địa phương/cấu hình khác chưa được xử lý đầy đủ. Chưa đo chi phí/độ trễ live.
- **Bước tiếp theo:** chưa còn bước bắt buộc trong phần dọn Jev/FAQ legacy; không xóa test validator FAQ.

## Tài liệu luồng AI chat Jev và FAQ (2026-10-10)

- **Mục tiêu hiện tại:** đặt bản thiết kế chi tiết về Jev, FAQ tự tích lũy, truy xuất nguồn và tư vấn xe vào đúng thư mục P-148 chính để người dùng đọc; không sửa code.
- **Việc đã hoàn thành:** tạo docs/ai-chat-logic-proposal.md trong thư mục P-148 này; đối chiếu đường dẫn với code thực tế và ghi rõ chat endpoint hiện mới là TODO, catalog Data v4 và bộ xếp hạng xe đã có.
- **Việc đang làm:** đã bàn giao tài liệu để người dùng đọc và góp ý.
- **File đã sửa/tạo:** docs/ai-chat-logic-proposal.md (tạo), WORK_STATUS.md (cập nhật). Không sửa code.
- **Quyết định quan trọng:** mọi tin nhắn qua một lượt Jev; FAQ chỉ dùng lại sau khi kiểm ý nghĩa, điều kiện và phiên bản nguồn P-148; FAQ tự tạo hết hạn sau 30 ngày không hỏi lại; ngữ cảnh phiên có TTL riêng; gợi ý xe thiếu thông tin chỉ là tạm thời.
- **Lỗi/vấn đề còn tồn tại:** đây là đề xuất chưa triển khai/đo hiệu quả; src/api/endpoints/chat.py trong checkout này chỉ có TODO; chưa có dữ liệu giao dịch mua hoàn tất để thống kê người mua tương tự; TTL phiên và ngưỡng Jev cần kiểm thử.
- **Bước tiếp theo:** chưa còn bước bắt buộc trong phần dọn Jev/FAQ legacy; không xóa test validator FAQ.

## Agent V2 greenfield baseline (2026-10-04)

- **Mục tiêu:** một runtime Agent V2 sạch, typed, Data-v4-only để A/B/C/D phát triển song song.
- **Đã hoàn thành:** xóa Agent/guardrails V1; tạo `src/agent/**`; tách deterministic tools sang `src/tools/**`; `/chat` gọi `src.agent.orchestrator.respond`; thêm contract 2.0, ownership, fixtures và structural tests.
- **Đang làm:** baseline scaffold đã chạy; A/B/C/D chưa triển khai intelligence/benchmark cuối của từng owner.
- **Quyết định:** Git history là rollback; không legacy mode, không reviewer/repair chain, không Data v3 trong Agent V2; runtime model duy nhất là GPT-6-Luna.
- **Kiểm tra:** full backend baseline 72 tests pass; Data v4/Ruff/frontend verification được ghi trong `reports/agent_v2_greenfield_baseline_report.md`.
- **Bước tiếp theo:** chưa còn bước bắt buộc trong phần dọn Jev/FAQ legacy; không xóa test validator FAQ.

## Chuẩn hóa lệnh chạy local (2026-09-30)

- **Mục tiêu:** hướng dẫn setup/chạy app bằng một lệnh PowerShell.
- **Đã hoàn thành:** tạo `RUNBOOK.md` và `run.ps1`; Compose nối backend tới PostgreSQL; script đồng bộ pnpm, chọn cổng API còn trống; thêm `psycopg[binary]` vào requirements để backend không còn restart.
- **Đang làm:** đã kiểm tra runtime, chuẩn bị bàn giao lệnh chạy local.
- **File sửa/tạo:** `WORK_STATUS.md`, `RUNBOOK.md`, `run.ps1`, `.dockerignore`, `docker-compose.yml`, `requirements.txt`, README.
- **Quyết định:** giữ `.env` hiện có nguyên vẹn; hướng dẫn chi tiết ở `RUNBOOK.md`; `WORK_STATUS.md` chỉ theo dõi trạng thái công việc.
- **Kiểm tra:** Docker Engine Client/Server kết nối được; build backend mới thành công; PostgreSQL healthy; `GET /health` trả `ok`; `GET /api/v1/vehicles` trả 10 xe; trang chủ frontend trả HTTP 200; Next.js báo Ready.
- **Lỗi/vấn đề:** lần đầu build trên máy/cache mới cần tải nhiều Python package; hiện không còn lỗi khởi động quan sát được.
- **Bước tiếp theo:** chưa còn bước bắt buộc trong phần dọn Jev/FAQ legacy; không xóa test validator FAQ.




## File môi trường CLI (2026-10-10)

- **Mục tiêu hiện tại:** tạo `.env` trong `chat_cli_lab` để người dùng tự điền khóa Jev và model.
- **Việc đã hoàn thành:** sao chép `.env.example` thành `chat_cli_lab/.env`; xác nhận file tồn tại, nội dung khớp mẫu và `.gitignore` bỏ qua `.env`.
- **Việc đang làm:** đã bàn giao đường dẫn và lệnh chạy live.
- **File đã sửa/tạo:** `chat_cli_lab/.env` (mới, hai khóa API để trống), `WORK_STATUS.md` (cập nhật).
- **Quyết định quan trọng:** không sao chép khóa từ `.env` gốc vì người dùng chọn tự nhập khóa sau; giữ URL/model mặc định từ mẫu.
- **Lỗi/vấn đề còn tồn tại:** chưa thể chạy live đến khi có cả `TYPESAFE_API_KEY` và `OPENAI_API_KEY`; CLI cần `--env-file .env` vì chưa tự nạp file.
- **Bước tiếp theo cần làm:** người dùng điền khóa trực tiếp vào `.env` rồi chạy `./run.ps1 -Mode live --env-file .env` tại thư mục CLI; không đưa khóa vào chat hoặc Git.
## Cấu hình endpoint CLI theo người dùng (2026-10-10)

- **Mục tiêu hiện tại:** cập nhật `.env` của CLI theo URL và model người dùng cung cấp, giữ hai khóa để trống để họ tự điền.
- **Việc đã hoàn thành:** ghi đúng `TYPESAFE_API_URL=https://openrouter.ai`, `TYPESAFE_MODEL_NAME=typesafe/jev-router`, `OPENAI_BASE_URL=https://api.vilao.ai/v1`, `MODEL_NAME=gmm/cx/gpt-6-luna`; xác nhận cả bốn giá trị khớp và hai khóa còn trống.
- **Việc đang làm:** bàn giao cấu hình và cảnh báo về khả năng tương thích live.
- **File đã sửa/tạo:** `chat_cli_lab/.env`, `WORK_STATUS.md`; không sửa code CLI.
- **Quyết định quan trọng:** giữ nguyên cấu trúc người dùng đưa, không tự đổi `jev-router` sang model Jev khác.
- **Lỗi/vấn đề còn tồn tại:** `main.py` chưa nạp `TYPESAFE_MODEL_NAME`; `providers.py` vẫn gửi `jev-latest` đến URL `TYPESAFE_API_URL` như endpoint hoàn chỉnh. Theo tài liệu OpenRouter, typed Decisions dùng `/api/alpha/decisions`; vì vậy cấu hình hiện tại chưa thể xác nhận chạy live. Endpoint/model Vilao cũng chưa có key để kiểm thử.
- **Bước tiếp theo cần làm:** người dùng điền khóa; trước khi chạy live, cần chỉnh adapter Jev theo API OpenRouter và chọn model Decisions phù hợp hoặc xác nhận muốn dùng `jev-router` cho mục đích khác.
## CLI live chỉ cần điền khóa (2026-10-10)

- **Mục tiêu hiện tại:** sửa CLI độc lập để tự đọc `.env` và gọi Jev 1.13 qua OpenRouter Decisions API, sau đó người dùng chỉ cần điền hai khóa để thử live.
- **Việc đã hoàn thành:** đổi `.env` và `.env.example` sang `https://openrouter.ai/api/alpha/decisions` với `typesafe/jev-1.13`; `main.py` tự đọc `.env` khi live và nhận `TYPESAFE_MODEL_NAME`; `providers.py` gửi state object/model được cấu hình; cập nhật README; thêm 2 test cấu hình/adapter. Chạy 12/12 test đạt; smoke `run.ps1 -Mode live --stats` với khóa giả đạt, không gọi mạng.
- **Việc đang làm:** bàn giao cách điền khóa và chạy live cho người dùng.
- **File đã sửa/tạo:** `chat_cli_lab/.env`, `.env.example`, `main.py`, `providers.py`, `README.md`, `tests/test_config.py`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** dùng Jev 1.13 dạng Decisions theo lựa chọn của người dùng; khóa Jev là khóa OpenRouter; giữ endpoint/model viết Vilao do người dùng cung cấp. Biến môi trường hiện có ưu tiên hơn `.env`.
- **Lỗi/vấn đề còn tồn tại:** chưa gọi API Jev/Vilao thật vì hai khóa còn trống; test đầu tiên bị sandbox chặn thư mục tạm mặc định, chạy lại với TEMP trong workspace thì toàn bộ đạt. Bốn lỗi logic FAQ/đa xe/riêng tư trong rà soát trước vẫn chưa sửa vì ngoài phạm vi cấu hình.
- **Bước tiếp theo cần làm:** người dùng điền `TYPESAFE_API_KEY` và `OPENAI_API_KEY` trực tiếp vào `.env`, chạy `./run.ps1 -Mode live 'Xe Amio S2 giá bao nhiêu?' --trace`; nếu provider từ chối hoặc định dạng phản hồi khác, kiểm tra lỗi thật rồi chỉnh adapter.

## Kiểm thử live CLI Jev/FAQ (2026-10-10)

- **Mục tiêu hiện tại:** chạy API live với khóa người dùng đã điền, không mở hoặc hiển thị `.env`; tạo bộ câu hỏi Markdown để người dùng tự kiểm tra.
- **Việc đã hoàn thành:** Jev và model viết đã trả lời qua CLI live. Kiểm tra giá Amio S2 có nguồn, câu hỏi diễn đạt lại trúng FAQ, câu hỏi chống cháy trả lời thiếu chứng cứ, câu chỉ nêu hồ sơ "Tôi là học sinh", gợi ý mua xe và câu hỏi hai ý giá + thời gian sạc. Tạo `chat_cli_lab/CAU_HOI_TEST_LIVE.md` ghi lệnh chạy, ca kiểm tra, kỳ vọng và kết quả đã quan sát. Sửa dòng lệnh live bị hỏng trong `chat_cli_lab/README.md`.
- **Việc đang làm:** bàn giao kết quả và hướng dẫn tự chạy; chưa sửa các lỗi logic phát hiện trong live test.
- **File đã sửa/tạo:** `chat_cli_lab/CAU_HOI_TEST_LIVE.md` (mới), `chat_cli_lab/README.md` (sửa), `WORK_STATUS.md` (cập nhật). Không đọc/hiển thị nội dung `.env` và không sửa catalog hay code app.
- **Quyết định quan trọng:** dùng `--db ':memory:'` cho kiểm thử live để không ghi vào FAQ SQLite đang dùng; CLI tự nạp `.env` ở bên trong. Chỉ dùng nguồn catalog P-148.
- **Lỗi/vấn đề còn tồn tại:** live test sai với câu "Amio S2 sạc nhanh mất bao lâu?" (trả thời gian sạc tiêu chuẩn), "So sánh giá Amio S2 và Viper" (bỏ Viper), "Amio S2 giá ở Hà Nội bao nhiêu?" (trả giá chung không phân biệt địa phương). Đoạn nguồn RAG cho chống cháy có phần chưa sát câu hỏi. Rủi ro FAQ lưu trả lời gắn hồ sơ phiên là phát hiện từ rà soát code trước, chưa xác nhận lại bằng kiểm tra DB live. Chưa đo độ trễ/chi phí tổng thể hay kiểm thử toàn bộ bộ câu hỏi.
- **Bước tiếp theo cần làm:** người dùng chạy theo `CAU_HOI_TEST_LIVE.md`, ghi thêm ca sai; sửa khóa FAQ theo điều kiện tốc độ sạc/địa phương, xử lý nhiều xe, và kiểm soát thông tin hồ sơ phiên trước khi ghép vào app.

## Demo live hiển thị trên màn hình (2026-10-10)

- **Mục tiêu hiện tại:** cho người dùng xem CLI gọi API live và tự hỏi tiếp trên màn hình.
- **Việc đã hoàn thành:** chạy ca hỏi giá Amio S2 qua Jev/writer, nhận giá có trích nguồn và nhãn Jev; mở cửa sổ PowerShell riêng trong phiên desktop để lần lượt hiển thị ca giá, ca sạc nhanh và sau đó vào CLI tương tác. Xác nhận tiến trình `python.exe main.py --mode live --trace --db :memory:` đang chạy trong cửa sổ này.
- **Việc đang làm:** cửa sổ CLI live đang chờ người dùng nhập câu hỏi.
- **File đã sửa/tạo:** `WORK_STATUS.md`; script demo tạm ở thư mục Temp của Windows, không sửa code CLI, catalog hoặc `.env`.
- **Quyết định quan trọng:** demo dùng FAQ trong RAM; CLI tự nạp khóa từ `.env`, trợ lý không mở hoặc in nội dung file này.
- **Lỗi/vấn đề còn tồn tại:** tab terminal trong panel Codex trả trạng thái chờ hiển thị nên dùng cửa sổ PowerShell desktop. Ba lỗi logic đã ghi trong mục kiểm thử live vẫn còn.
- **Bước tiếp theo cần làm:** người dùng xem kết quả trong cửa sổ PowerShell và nhập câu hỏi trực tiếp; gõ `/quit` để thoát.

## Sửa cách hiển thị demo live (2026-10-10)

- **Mục tiêu hiện tại:** đảm bảo người dùng thấy câu trả lời live ngay trong cửa sổ PowerShell và tiếp tục nhập câu hỏi.
- **Việc đã hoàn thành:** phát hiện `run.ps1` có `exit $LASTEXITCODE` làm script demo ban đầu ngừng sớm; chuyển demo sang gọi `main.py` trực tiếp. Đặt UTF-8 cho console và đường ống ghi log, chạy lại hai ca live. Xác nhận log hiển thị tiếng Việt đúng: giá Amio S2 12.000.000 VNĐ có nguồn; câu sạc nhanh hiện trả 4,5 giờ sạc tiêu chuẩn (lỗi logic đã biết). Cửa sổ đang chạy `main.py --mode live --trace --db :memory:` cho người dùng nhập câu hỏi.
- **Việc đang làm:** bàn giao cửa sổ tương tác cho người dùng.
- **File đã sửa/tạo:** `WORK_STATUS.md`; script/log demo trong thư mục Temp của Windows. Không sửa code CLI, catalog hay `.env`.
- **Quyết định quan trọng:** gọi Python trực tiếp chỉ cho demo trên màn hình; dữ liệu FAQ dùng RAM và log chỉ ghi câu trả lời, nguồn, trace.
- **Lỗi/vấn đề còn tồn tại:** logic câu sạc nhanh vẫn sai; chưa sửa trong lượt này.
- **Bước tiếp theo cần làm:** người dùng nhập câu hỏi vào cửa sổ PowerShell tại `Bạn:`; gõ `/quit` để thoát.

## Nguyên nhân câu sạc nhanh trả sai (2026-10-10)

- **Mục tiêu hiện tại:** giải thích vì sao demo trả 4,5 giờ sạc tiêu chuẩn cho câu hỏi sạc nhanh; không sửa code.
- **Việc đã hoàn thành:** đối chiếu trace live với parser, Jev schema, FAQ key, hàm chuẩn hóa, truy xuất nguồn và catalog Amio S2.
- **Việc đang làm:** bàn giao giải thích nguyên nhân cho người dùng.
- **File đã sửa/tạo:** `WORK_STATUS.md`; không sửa mã CLI, Data v4 hoặc `.env`.
- **Quyết định quan trọng:** câu trả lời đúng hiện tại phải nêu chưa có số liệu sạc nhanh đã xác minh; 4,5 giờ chỉ là thời gian sạc tiêu chuẩn, không được dùng làm thời gian sạc nhanh.
- **Lỗi/vấn đề còn tồn tại:** parser/Jev chỉ gán nhãn `charging`; FAQ key không chứa loại sạc; câu chuẩn hóa mặc định `sạc tiêu chuẩn`; hàm `DataSource.charging()` luôn lấy `standard_charge_hours`. Catalog Amio S2 có `standard_charge_hours=4.5`, `fast_dc_charge_supported=null`, không có thời gian sạc nhanh. Demo ban đầu không vào chế độ tương tác vì wrapper `run.ps1` có `exit $LASTEXITCODE`; đầu ra qua pipeline chưa đặt UTF-8 bị lỗi dấu, đã khắc phục trong script demo tạm.
- **Bước tiếp theo cần làm:** nếu được yêu cầu sửa, tách loại sạc ngay từ parser/Jev, tạo FAQ key theo loại sạc, truy xuất đúng trường dữ liệu và từ chối kết luận sạc nhanh khi thiếu chứng cứ.

## Kiểm tra Jev với viết tắt và sai chính tả (2026-10-10)

- **Mục tiêu hiện tại:** trả lời liệu Jev trong CLI hiểu câu viết tắt/sai chính tả; không sửa code.
- **Việc đã hoàn thành:** chạy 3 câu live với FAQ `:memory:`. `Amio S2 giá bn?` -> Jev `price`, trả giá có nguồn. `Amio S2 sạc nhah mất bao lâu?` -> Jev `charging`, nhưng tầng truy xuất vẫn trả 4,5 giờ sạc tiêu chuẩn. `Amio S2 sacc nhah mat bao lau?` -> Jev `policy`, câu trả lời thiếu chứng cứ và trích đoạn không sát.
- **Việc đang làm:** bàn giao kết luận có giới hạn cho người dùng.
- **File đã sửa/tạo:** `WORK_STATUS.md`; không sửa CLI, Data v4 hoặc `.env`.
- **Quyết định quan trọng:** Jev có thể nhận ra một số biến thể nhưng không bảo đảm; `confidence` trong trace là độ tin cậy loại tin nhắn, không chứng minh mọi intent và slot đều đúng.
- **Lỗi/vấn đề còn tồn tại:** parser chỉ bỏ dấu, chưa sửa lỗi chính tả hay mở rộng viết tắt; FAQ candidates được tìm trước Jev theo intent parser nên lỗi đầu vào có thể làm mất ứng viên. Tầng truy xuất sạc nhanh vẫn sai như mục trước.
- **Bước tiếp theo cần làm:** nếu sửa, thêm chuẩn hóa có kiểm soát cho viết tắt/lỗi chính tả phổ biến, phân biệt loại sạc, kiểm tra nhãn Jev và slot trước FAQ, dùng ca tiếng Việt làm bộ đánh giá.

## Rà soát luồng Jev/FAQ bằng test đối chứng (2026-10-10)

- **Mục tiêu hiện tại:** chạy test, giải thích từng nguyên nhân và đề xuất cải thiện trong chat; người dùng yêu cầu chưa sửa code.
- **Việc đã hoàn thành:** 12/12 unittest đạt (gồm fake Jev/writer, không chứng minh đúng live). Chạy 9 ca live một lượt với FAQ `:memory:`: sạc tiêu chuẩn đúng; sạc nhanh sai dù Jev `charging`; lỗi nhẹ `nhah` vẫn `charging` nhưng trả sai; lỗi nặng `sacc nhah` Jev `policy` và RAG lấy đoạn không liên quan; `giá bn` đúng; `e là hs, muốn mua xe` bị mất hồ sơ học sinh; so sánh Amio S2/Viper chỉ trả Amio S2; giá `HN` bị trả giá chung; chống cháy `ko` không khẳng định thiếu chứng cứ. Chạy hai chuỗi live FAQ cùng phiên: sạc thường rồi sạc nhanh có cùng key, Jev từ chối FAQ candidate lượt thứ hai nhưng kết quả vẫn lấy sạc thường; giá chuẩn, `bn tiền`, rồi diễn đạt lại cho route lần lượt source_lookup, source_lookup, faq_hit với một mục FAQ. Kiểm tra offline xác nhận sạc nhanh/thường cùng FAQ key; giá chung/HN và câu nhiều xe cũng cùng key. RAG cho `sacc nhah` khớp chủ yếu tên Amio S2 và từ `mat`, lấy đoạn 'mất phanh'.
- **Việc đang làm:** tổng hợp kết luận và thứ tự sửa ưu tiên cho người dùng ngay trong chat.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md`; không sửa code CLI, Data v4 hoặc `.env`, không tạo báo cáo riêng.
- **Quyết định quan trọng:** phân biệt lỗi Jev gán nhãn sai với lỗi sau Jev làm mất slot/điều kiện. Trace `confidence` hiện là tin cậy `message_type`, không phải bảo đảm intent/slot đúng. FAQ hit vẫn gọi Jev; Jev có thể từ chối FAQ candidate nhưng key thiếu điều kiện vẫn làm upsert vào cùng mục.
- **Lỗi/vấn đề còn tồn tại:** parser thiếu chuẩn hóa viết tắt/lỗi chính tả; FAQ candidates lấy trước Jev theo intent parser; schema Jev chưa tách loại sạc/địa phương/danh sách xe/hồ sơ; extractor chỉ giữ một xe; khóa FAQ bỏ các điều kiện làm đổi đáp án; DataSource.charging chỉ lấy standard_charge_hours; RAG dựa overlap token và có thể chọn nguồn không sát; chưa đo chất lượng trên bộ golden có nhãn hoặc chi phí tổng gồm writer.
- **Bước tiếp theo cần làm:** chờ người dùng duyệt hướng cải thiện; ưu tiên tách và xác thực slot, ràng buộc đáp án theo loại fact, hoàn thiện FAQ key và kiểm tra nguồn, sau đó mới tối ưu typo/FAQ retrieval và benchmark live.

## Kế hoạch cải thiện Jev/FAQ/RAG, chưa triển khai (2026-10-10)

- **Mục tiêu hiện tại:** soạn kế hoạch giải pháp và schema điều kiện dựa trên 9 ca live, chỉ trình bày trong chat; người dùng chưa muốn sửa code.
- **Việc đã hoàn thành:** đọc lại WORK_STATUS và xác nhận code hiện tại: parser chỉ có một vehicle_id; charging luôn lấy standard_charge_hours; FAQ key thiếu charge_type/location/multi-vehicle; candidates lấy trước Jev và save dùng cùng key. Lập thứ tự ưu tiên: chốt bộ regression, schema QueryFrame/FactMatch, guard dữ kiện, FAQ v2, chuẩn hóa typo/viết tắt, kiểm nguồn RAG, đo chất lượng/chi phí trước ghép app.
- **Việc đang làm:** bàn giao kế hoạch chi tiết trong chat; chưa triển khai.
- **File đã sửa/tạo:** chỉ WORK_STATUS.md theo AGENTS.md; không sửa code CLI, catalog, .env và không tạo file kế hoạch riêng.
- **Quyết định quan trọng:** giữ một lượt Jev cho mỗi câu như người dùng chọn; Jev quyết định hữu hạn trên các ứng viên, code kiểm chéo điều kiện tường minh; không dùng 4,5 giờ tiêu chuẩn làm đáp án sạc nhanh; chỉ đưa câu có chứng cứ khớp điều kiện vào FAQ dùng chung. Retrieval hybrid/embedding chỉ cân nhắc sau khi có benchmark cho thấy cần thiết.
- **Lỗi/vấn đề còn tồn tại:** hiện mới là kế hoạch, chưa có schema/gates trong runtime; FAQ key collision và các lỗi live vẫn tồn tại. Đánh giá của Claude nói đúng về nguy cơ ghi đè nhưng lượt sạc nhanh quan sát được là source_lookup do Jev từ chối FAQ candidate, chưa chứng minh lần sau chắc chắn faq_hit.
- **Bước tiếp theo cần làm:** người dùng đọc schema, chín ca regression, thứ tự triển khai và tiêu chí đạt trong chat; chỉ sửa CLI khi người dùng yêu cầu.

## Rà kế hoạch để tránh fix cứng (2026-10-10)

- **Mục tiêu hiện tại:** rà các giả định cố định trong kế hoạch Jev/FAQ/RAG; chỉ trả lời trong chat, chưa sửa code.
- **Việc đã hoàn thành:** đối chiếu kế hoạch với code hiện tại. Phân biệt ràng buộc do người dùng chọn (Data P-148, mỗi câu hỏi live qua Jev, FAQ tự tạo hết hạn 30 ngày) với giá trị không nên đóng cứng (loại sạc/loại giá/danh sách xe/địa phương, mapping viết tắt, ngưỡng confidence, số ứng viên FAQ/RAG, một xe duy nhất, giá gồm pin mặc định). Nhận ra quy tắc 'code và Jev lệch thì luôn hỏi lại' quá cứng; cần phân xử theo chứng cứ của từng slot. Chín câu live chỉ là seed regression, chưa đủ làm tiêu chí chất lượng toàn diện.
- **Việc đang làm:** bàn giao bản chỉnh kế hoạch trong chat.
- **File đã sửa/tạo:** chỉ WORK_STATUS.md; không sửa code, catalog, .env hoặc tài liệu kế hoạch riêng.
- **Quyết định quan trọng:** schema điều kiện và FAQ key sẽ lấy các facet làm đổi đáp án theo loại intent từ metadata/versioned config; dữ liệu sản phẩm lấy từ catalog, không gắn tên xe/số liệu vào quy tắc. Các ngưỡng và top-k phải được hiệu chỉnh bằng tập test có nhãn, có giới hạn chi phí cấu hình. Điều kiện người dùng nói tường minh được giữ; khi mâu thuẫn với Jev thì đánh giá theo mức chứng cứ, không mặc định hỏi lại mọi trường hợp.
- **Lỗi/vấn đề còn tồn tại:** đây chỉ là rà kế hoạch; hardcode trong CLI hiện tại chưa được sửa. Ngưỡng 0.55/0.65/0.8, 30 ngày, mặc định giá gồm pin, standard_charge_hours và một vehicle_id vẫn trong code.
- **Bước tiếp theo cần làm:** người dùng xem kế hoạch đã chỉnh; chỉ triển khai khi có yêu cầu.

## Bộ acceptance test cho CLI chat (2026-10-10)

- **Mục tiêu hiện tại:** tạo bộ test chặt chẽ với câu hỏi và kết quả mong đợi trong code, không sửa logic chat hoặc catalog.
- **Việc đã hoàn thành:** tạo `chat_cli_lab/acceptance/golden_cases.py` với 37 câu hỏi có nhãn/slot/đáp án/nguồn đích; `checks.py` kiểm câu trả lời; `test_target_behavior.py` dùng Jev/writer giả để cô lập luồng sau Jev; `test_invariants.py` kiểm 25 điều kiện FAQ, phiên, TTL, lỗi provider, PII, câu quá dài và khóa; `run_live.py` chạy live tùy chọn với FAQ bộ nhớ và đo thời gian; `README.md` hướng dẫn chạy. Bộ gốc 12/12 đạt. Acceptance offline 62 ca: 36 đạt, 26 trượt do hành vi CLI hiện tại chưa đạt hợp đồng đích. Live 3 ca: giá Amio đạt; sạc nhanh và so sánh hai xe trượt. Đã kiểm cú pháp toàn bộ file test và danh sách 37 ID duy nhất.
- **Việc đang làm:** bàn giao file và kết quả để người dùng tự chạy, chưa sửa runtime.
- **File đã sửa/tạo:** chỉ tạo `chat_cli_lab/acceptance/{golden_cases.py,checks.py,test_target_behavior.py,test_invariants.py,run_live.py,README.md}` và cập nhật `WORK_STATUS.md`. Không đọc/chỉnh `.env`, không sửa `logic.py`, `parse.py`, `data_source.py`, `storage.py`, `providers.py`, `main.py` hoặc Data v4.
- **Quyết định quan trọng:** số liệu và source ID trong golden case được đối chiếu Data v4 2026-10-10; thay catalog thì rà lại oracle. Ca offline dùng fake Jev để tách lỗi Jev khỏi lỗi sau Jev; live phải chạy riêng. Chỉ kiểm chi phí API bằng số lượt gọi fake và đo latency live tùy chọn; CLI chưa xuất đầy đủ usage của model viết để kiểm token tổng.
- **Lỗi/vấn đề còn tồn tại:** 26 ca acceptance đỏ tập trung vào slot `charge_type`, `location`, `vehicles`, hồ sơ viết tắt; FAQ key collision; lưu FAQ thiếu chứng cứ; diễn đạt cấu hình pin không thân thiện; RAG gắn đoạn chưa sát. Live core chưa chạy hết 11 ca vì mỗi câu tốn API; mới chạy 3 ca đại diện. Không sửa lỗi sản phẩm theo phạm vi yêu cầu hiện tại.
- **Bước tiếp theo cần làm:** người dùng xem bộ test và chạy `py -3 -m unittest discover -s chat_cli_lab\acceptance -p 'test_*.py' -v`; khi cho phép triển khai, sửa từng tầng parser/QueryFrame, fact matching, khóa và chính sách lưu FAQ, relevance nguồn; chạy lại 62 ca và 11 ca live cốt lõi trước khi ghép app.

## Triển khai luồng QueryFrame/FAQ/RAG trong CLI (2026-10-10)

- **Mục tiêu hiện tại:** sửa logic CLI theo kế hoạch để qua bộ test mà không đổi test, không gắn điều kiện theo từng câu/xe, và trả lời đúng câu ngoài fixture.
- **Việc đã hoàn thành:** parser nhận nhiều xe, loại sạc, địa phương, loại giá, số pin, hồ sơ viết tắt/sai chính tả có kiểm soát, tên xe không thuộc catalog; FAQ key v2 theo facet ảnh hưởng đáp án; DataSource chọn đúng fact từ catalog, từ chối sạc nhanh/giá vùng khi thiếu dữ liệu, thêm tính năng/thông số/chính sách theo nguồn; FAQ chỉ lưu fact có nguồn hoặc câu “chưa xác minh” định tính tách biệt; giữ hồ sơ/gợi ý trong phiên. Bộ acceptance 62/62 và test gốc 12/12 đạt. Live core 11/11 đạt. Live toàn bộ lượt đầu 34/37; 3 ca còn lại bị nhánh Jev làm rõ sớm, đã sửa và chạy lại riêng 3/3 đạt.
- **Việc đang làm:** chạy lại toàn bộ 37 ca live; rà câu mới ngoài fixture và các lỗi biên.
- **File đã sửa/tạo:** `chat_cli_lab/parse.py`, `chat_cli_lab/data_source.py`, `chat_cli_lab/logic.py`, `WORK_STATUS.md`. Không sửa `chat_cli_lab/acceptance/*`, `chat_cli_lab/tests/*`, catalog Data v4 hoặc `.env`.
- **Quyết định quan trọng:** Jev vẫn gọi mỗi lượt live; nhãn Jev được đối chiếu với điều kiện tường minh từ parser. Đáp án định lượng chỉ lấy fact cùng điều kiện; khi thiếu thì nói rõ và không cache như fact. Câu thiếu xe đi qua unit có trạng thái để kiểm chứng; câu hỏi định tính chưa có chứng cứ có thể cache lời từ chối an toàn với khóa theo phủ định/câu hỏi, không cache đoạn RAG yếu.
- **Lỗi/vấn đề còn tồn tại:** cần xác nhận lại 37/37 live sau thay đổi; chưa đo tổng token model viết vì CLI chưa xuất usage đầy đủ; phần RAG open-ended vẫn giới hạn ở đoạn liên quan và không suy fact trực tiếp khi nguồn không rõ.
- **Bước tiếp theo cần làm:** hoàn tất live all, chạy test gốc/acceptance lần cuối, kiểm file diff và báo cách chạy cùng giới hạn thực tế.

## Hoàn tất sửa logic CLI và xác nhận cuối (2026-10-10)

- **Mục tiêu hiện tại:** hoàn tất luồng theo kế hoạch, qua toàn bộ test mà không sửa test case, kiểm câu ngoài fixture.
- **Việc đã hoàn thành:** bản cuối đạt test gốc 12/12, acceptance offline 62/62, golden live 37/37 (runner dùng FAQ `:memory:` từng câu). Chạy 57 câu tự sinh trên 19 xe active; kiểm thêm câu không có trong fixture về tên xe lạ, giá vùng/trả góp, 0 pin, sạc DC, loại pin, tính năng, bảo hành và thuê pin. Xác minh DataSource đọc được field fast-charge/offer-context mới nếu catalog bổ sung; FAQ cũ quá 30 ngày được dọn lúc mở. Rà mã sản phẩm không có tên xe hoặc thông số xe gắn cứng.
- **Việc đang làm:** bàn giao kết quả và cách chạy; không còn bước sửa bắt buộc trong phạm vi CLI độc lập.
- **File đã sửa/tạo:** `chat_cli_lab/parse.py`, `chat_cli_lab/data_source.py`, `chat_cli_lab/logic.py`, `chat_cli_lab/storage.py`, `chat_cli_lab/providers.py`, `chat_cli_lab/main.py`, `chat_cli_lab/settings.py` (mới), `chat_cli_lab/README.md`, `chat_cli_lab/acceptance/README.md`, `WORK_STATUS.md`. Không sửa `chat_cli_lab/acceptance/golden_cases.py`, `checks.py`, `test_target_behavior.py`, `test_invariants.py`, `run_live.py`, test gốc, Data v4 hoặc `.env` trong task sửa logic này.
- **Quyết định quan trọng:** fact/nguồn lấy từ catalog, các ngưỡng heuristic có biến cấu hình và không gắn mẫu xe/số tiền; Jev vẫn gọi mỗi lượt live, parser kiểm điều kiện tường minh; FAQ dùng khóa facet và fingerprint; chỉ cache fact có nguồn hoặc câu từ chối định tính an toàn. Hồ sơ/gợi ý và transcript không lưu vào FAQ chung.
- **Lỗi/vấn đề còn tồn tại:** Data v4 không có giá lăn bánh/trả góp theo vùng hoặc thời gian sạc nhanh cho các ca đã hỏi, nên CLI trả thiếu chứng cứ. RAG câu hỏi mở còn dùng lexical relevance thay vì embedding; không kết luận nếu nguồn không trực tiếp. Chưa đo tổng chi phí token của model viết; chưa ghép vào ứng dụng P-148 chính.
- **Bước tiếp theo cần làm:** người dùng chạy CLI và thử câu riêng; nếu phát hiện ca ngoài phạm vi này trả sai, bổ sung ca tái hiện thật rồi sửa theo schema. Chỉ ghép vào app sau khi người dùng chấp nhận CLI và đánh giá nguồn/độ trễ/chi phí phù hợp.

## Tiếp tục kiểm tra chat_cli_lab (2026-10-10)

- **Mục tiêu hiện tại:** đối chiếu trạng thái đã ghi với code hiện tại và xác định yêu cầu tiếp theo của người dùng cho CLI.
- **Việc đã hoàn thành:** đọc `WORK_STATUS.md`, README và các module chính; xác nhận nhánh `NguyenMinhHien`, `chat_cli_lab/` vẫn chưa được Git theo dõi. Chạy lại 12/12 test gốc và 62/62 acceptance offline bằng `C:\Users\DELL\miniconda3\python.exe`. Smoke offline với câu “Amio S2 sạc nhanh mất bao lâu?” trả thiếu chứng cứ đúng như catalog, đọc được 19 xe.
- **Việc đang làm:** chờ người dùng xác định muốn sửa lỗi cụ thể, mở rộng kiểm thử hay chuẩn bị tích hợp vào app.
- **File đã sửa/tạo:** chỉ cập nhật `WORK_STATUS.md` trong lượt này; chưa sửa code CLI, test, catalog hoặc `.env`.
- **Quyết định quan trọng:** chưa chạy live API và chưa đổi runtime khi phạm vi tiếp theo chưa rõ. Dùng Python trong Miniconda để kiểm tra vì `py -3` tại shell hiện tại báo không tìm thấy Python.
- **Lỗi/vấn đề còn tồn tại:** README dùng `py -3` nhưng launcher hiện không tìm được bản Python trong môi trường shell này; bản Python Miniconda chạy test và CLI được. Chưa xác minh lại 37 ca live trong lượt này.
- **Bước tiếp theo cần làm:** nhận mục tiêu cụ thể từ người dùng; thực hiện và kiểm tra đúng phạm vi đó, rồi cập nhật trạng thái.

## Rà các quy tắc fix cứng trong chat_cli_lab (2026-10-10)

- **Mục tiêu hiện tại:** kiểm tra có tên xe/câu test/số liệu gắn cứng trong runtime hay quy tắc cố định gây sai khi câu hỏi hoặc catalog đổi.
- **Việc đã hoàn thành:** rà `main.py`, `parse.py`, `logic.py`, `data_source.py`, `storage.py`, `providers.py`, `settings.py`, `run.ps1`; không thấy tên Amio/Viper hoặc giá/thời gian sạc mẫu gắn cứng trong runtime. Kiểm chứng offline bằng FAQ `:memory:`: “Amio S2 giá Đà Nẵng bao nhiêu?” trả giá catalog chung vì `_location` không nhận địa phương viết trần; “Amio S2 có an toàn khi đi dưới mưa không?” mở đầu bằng kết luận về “chống cháy”; “Amio S2 sạc AC mất bao lâu?” lấy thời gian sạc tiêu chuẩn dù chưa đối chiếu phương pháp AC. Kiểm tra SQLite bộ nhớ xác nhận câu “Tôi là học sinh, Amio S2 có chống cháy không?” được lưu nguyên văn dưới dạng FAQ abstention.
- **Việc đang làm:** bàn giao kết quả audit; chưa sửa logic theo yêu cầu chỉ đọc và xem.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` trong lượt rà này; không sửa runtime, test, catalog hoặc `.env`.
- **Quyết định quan trọng:** phân biệt ràng buộc chủ đích (Data v4, Jev mỗi lượt live, FAQ 30 ngày) với heuristic/giả định cần kiểm soát. Kết quả code và kiểm chứng hiện tại được ưu tiên hơn mô tả cũ rằng hồ sơ không vào FAQ chung.
- **Lỗi/vấn đề còn tồn tại:** parser dùng bảng viết tắt/địa phương/intent cố định và ghi đè intent Jev khi regex nhận được; FAQ chỉ nhận diện PII dạng điện thoại/email; nhãn safety cố định về chống cháy; nhánh sạc chưa xác thực method AC; gợi ý xe ưu tiên `school_urban` cho học sinh. Các giới hạn top-k, độ dài, timeout và ngưỡng vẫn là giá trị cố định hoặc mặc định cấu hình, chưa được benchmark đầy đủ.
- **Bước tiếp theo cần làm:** nếu người dùng yêu cầu sửa, bổ sung ca tái hiện ngoài fixture cho các lỗi trên và sửa theo điều kiện/nguồn chung, sau đó chạy lại test offline và live phù hợp.

## Kế hoạch sửa các giả định fix cứng trong chat_cli_lab (2026-10-10)

- **Mục tiêu hiện tại:** trình bày kế hoạch sửa trực tiếp trong chat; chưa triển khai code.
- **Việc đã hoàn thành:** đối chiếu lại audit với code và acceptance. Lập thứ tự: bổ sung regression ngoài fixture; sửa QueryFrame và fact matching cho địa phương/phương pháp sạc; thay chính sách FAQ dựa trên raw message bằng mẫu public-safe và xử lý mục cũ; hòa giải parser/Jev theo chứng cứ từng trường; thay thông báo safety cố định bằng chủ đề thực và nguồn trực tiếp; rà xếp hạng học sinh và hiệu chỉnh các ngưỡng bằng benchmark.
- **Việc đang làm:** bàn giao kế hoạch để người dùng xem trước khi yêu cầu triển khai.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md`; không sửa code CLI, test, catalog, `.env` hoặc tạo file kế hoạch riêng.
- **Quyết định quan trọng:** không bổ sung tên xe/câu test/địa phương cụ thể vào runtime để vá từng ca. Slot cần giữ giá trị cùng nguồn trích từ câu; fact chỉ được dùng khi mọi điều kiện ảnh hưởng đáp án khớp; nếu điều kiện chưa nhận diện chắc thì hỏi lại hoặc báo thiếu dữ liệu. FAQ dùng allowlist điều kiện công khai thay vì lọc PII bằng vài regex. Giữ Data v4 chỉ đọc, Jev mỗi lượt live và TTL FAQ 30 ngày theo yêu cầu đã chọn.
- **Lỗi/vấn đề còn tồn tại:** các lỗi audit còn trong runtime; chưa có benchmark chi phí/độ trễ để chọn top-k và ngưỡng; FAQ SQLite hiện có có thể chứa canonical_question với hồ sơ phiên, cần chính sách chuyển đổi hoặc dọn mục cũ trước khi tái sử dụng.
- **Bước tiếp theo cần làm:** nếu người dùng yêu cầu triển khai, thêm test tái hiện trước, sửa theo từng tầng và chạy lại test gốc, acceptance offline, chuỗi nhiều lượt FAQ, rồi live có chọn lọc và toàn bộ golden khi cần.

## Đánh giá hướng đi về chất lượng trả lời của chat_cli_lab (2026-10-10)

- **Mục tiêu hiện tại:** trả lời người dùng liệu hướng CLI hiện tại có phù hợp với mục tiêu chất lượng câu trả lời.
- **Việc đã hoàn thành:** người dùng làm rõ phạm vi chỉ `chat_cli_lab` và ưu tiên chất lượng đáp án. Đối chiếu code hiện tại: `WriterClient.plan` trả `selected_fact_ids`, nhưng `logic.py` chỉ dùng `canonical_question`; nội dung đáp án được dựng bằng nhánh code và `render`. Parser vẫn ghi đè intent Jev khi nhận từ khóa; RAG dùng chồng lấp từ khóa; các ca mới ngoài golden đã chứng minh giá vùng, safety và sạc AC có lỗi. Các bộ test hiện có đạt nhưng chưa chứng minh chất lượng trên câu hỏi chưa thấy.
- **Việc đang làm:** bàn giao nhận định và mốc kiểm chứng chất lượng ngắn trong chat; chưa triển khai thêm.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md`; không sửa code CLI, test, catalog hoặc `.env`.
- **Quyết định quan trọng:** CLI độc lập, Data v4 làm nguồn và từ chối suy fact khi thiếu là nền đúng. Trước khi mở rộng FAQ/Jev hoặc tích hợp app, cần đánh giá câu hỏi tiếng Việt chưa dùng làm fixture, theo intent/slot, độ đúng fact/nguồn, mức trực tiếp và khả năng từ chối; so đối chứng lợi ích thật của Jev và writer với chi phí/độ trễ.
- **Lỗi/vấn đề còn tồn tại:** chưa có bộ đánh giá độc lập đủ rộng; `selected_fact_ids` của writer chưa tác động đến đáp án; FAQ có thể lưu hồ sơ trong canonical question; các lỗi điều kiện đã kiểm chứng chưa sửa.
- **Bước tiếp theo cần làm:** nếu người dùng yêu cầu, lập bộ câu hỏi giữ kín khỏi quy tắc triển khai, đo baseline hiện tại, ưu tiên sửa lỗi fact/nguồn và FAQ privacy theo nhóm nguyên nhân, sau đó chạy lại holdout và live đối chứng.

## Làm rõ vai trò chuẩn hóa và Jev trong CLI (2026-10-10)

- **Mục tiêu hiện tại:** giải thích chính xác liệu CLI fix cứng từng câu sai chính tả/viết tắt và Jev có tác dụng hay không.
- **Việc đã hoàn thành:** xác nhận `parse.py` có bảng viết tắt hữu hạn và tập thuật ngữ miền hữu hạn; sai chính tả được so mờ bằng `SequenceMatcher` trong tập thuật ngữ đó với ngưỡng cấu hình, còn tên xe tra alias catalog gần như khớp chính xác. Xác nhận live gọi Jev cho lượt hợp lệ; Jev còn kiểm confidence, cung cấp intent khi parser không nhận, phân loại message_type khi parser để `question`, và chọn FAQ candidate. Khi parser đã nhận intent, `logic.py` ghi đè intent Jev; Jev không trích trực tiếp các slot như địa phương/loại sạc, và nhãn `needs_clarification` hiện chỉ chặn FAQ hit.
- **Việc đang làm:** bàn giao giải thích trong chat; chưa sửa logic.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md`; không sửa code CLI, test, catalog hoặc `.env`.
- **Quyết định quan trọng:** không gọi Jev là vô dụng hoàn toàn; vai trò của Jev hiện hữu nhưng bị giới hạn và chưa được đo lợi ích đối với chất lượng đáp án.
- **Lỗi/vấn đề còn tồn tại:** khả năng nhận typo/viết tắt ngoài tập hữu hạn không được bảo đảm; parser có thể lấn át nhãn Jev và vẫn là nguồn trích điều kiện chính.
- **Bước tiếp theo cần làm:** nếu yêu cầu cải thiện, đo các câu viết tắt/sai chính tả chưa thấy và A/B vai trò Jev, rồi sửa theo nhóm lỗi thay vì thêm mẫu câu riêng lẻ.

## Đánh giá embedding cho CLI (2026-10-10)

- **Mục tiêu hiện tại:** trả lời liệu thêm embedding có xử lý được lỗi viết tắt/sai chính tả và vai trò Jev hay không.
- **Việc đã hoàn thành:** đối chiếu `storage.py:candidates` và `data_source.py:related`, hiện đều dùng chồng lấp từ khóa; embedding có thể cải thiện truy tìm FAQ/đoạn nguồn diễn đạt khác chữ. Đối chiếu `parse.py`, `logic.py`: embedding không tự sửa slot địa phương/loại sạc, không ngăn parser ghi đè intent Jev, không xác minh fact theo điều kiện và không ngăn hồ sơ vào FAQ.
- **Việc đang làm:** bàn giao khuyến nghị trong chat; chưa triển khai embedding.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md`; không sửa code CLI, test, catalog hoặc `.env`.
- **Quyết định quan trọng:** nếu thử embedding, chỉ dùng làm bước tìm ứng viên; điều kiện xe, phủ định, địa phương, loại giá/sạc, nguồn và hiệu lực vẫn phải kiểm bằng cấu trúc. Ưu tiên sửa lỗi fact/FAQ privacy đã biết, rồi benchmark retrieval tiếng Việt trên câu mới trước khi thêm độ phức tạp.
- **Lỗi/vấn đề còn tồn tại:** chưa có số đo chứng minh embedding cải thiện chất lượng trên bộ câu hỏi P-148; Jev hiện bị parser lấn át trong nhiều lượt, độc lập với retrieval.
- **Bước tiếp theo cần làm:** nếu người dùng muốn thử, lập tập query-source có nhãn, so keyword hiện tại với embedding/hybrid trên recall, độ liên quan, lỗi điều kiện, độ trễ và chi phí; chỉ tích hợp khi có lợi ích rõ.

## Tổng hợp hiện trạng và các hướng cải thiện chat_cli_lab (2026-10-10)

- **Mục tiêu hiện tại:** ghi rõ trạng thái thực tế của CLI và các lựa chọn cải thiện chất lượng câu trả lời để quyết định bước triển khai tiếp theo. Đây là đánh giá và kế hoạch, chưa phải thay đổi runtime.

### Hiện trạng đã kiểm tra

1. `chat_cli_lab/` là CLI thử nghiệm độc lập; đọc `data_v4` và dùng SQLite local cho FAQ. Nó chưa được ghép vào chat API của ứng dụng. Fact định lượng lấy từ catalog và có nguồn; thiếu fact đúng điều kiện thì nhiều nhánh đã biết cách từ chối. Không thấy tên xe, giá hoặc thời gian sạc mẫu gắn trực tiếp trong runtime.
2. `parse.py` dùng regex, bảng viết tắt hữu hạn và so khớp mờ với tập thuật ngữ miền hữu hạn. Nó không fix cứng từng câu hỏi, nhưng không bảo đảm hiểu từ viết tắt/sai chính tả mới. Tên xe chủ yếu khớp alias đọc từ catalog, không có bước sửa lỗi tên xe tổng quát.
3. Mỗi lượt live hợp lệ gọi Jev để lấy loại tin nhắn, intent, confidence và ứng viên FAQ. Tuy nhiên `logic.py` thay intent Jev bằng intent parser khi parser đã nhận được từ khóa. Jev không cấp các slot như địa phương hoặc loại sạc; `needs_clarification` hiện chủ yếu chặn FAQ hit. Vì vậy tác dụng của Jev đối với độ đúng cuối chưa được đo rõ.
4. `WriterClient.plan` trả câu hỏi chuẩn hóa và `selected_fact_ids`, nhưng `logic.py` chỉ dùng câu hỏi chuẩn hóa; đáp án cuối được code ghép từ fact/đoạn nguồn. Chi phí và độ trễ của lượt model này chưa được đối chiếu với phần cải thiện chất lượng thực sự.
5. FAQ candidate và RAG hiện xếp bằng chồng lấp từ khóa (`storage.py`, `data_source.py`). Cách này dễ bỏ lỡ câu gần nghĩa và có thể lấy đoạn chỉ liên quan yếu. FAQ khóa theo facet và fingerprint, hết hạn sau 30 ngày, nhưng bộ lọc dữ liệu riêng tư mới nhận diện điện thoại/email. Kiểm tra SQLite bộ nhớ đã xác nhận câu có “Tôi là học sinh” được lưu nguyên văn trong `canonical_question` của FAQ abstention; mô tả cũ rằng hồ sơ luôn ở phiên là không đúng với nhánh này.
6. Ca ngoài fixture đã tái hiện: hỏi giá Amio S2 tại Đà Nẵng nhưng nhận giá catalog chung; hỏi an toàn khi đi mưa nhưng lời mở đầu nói “chống cháy”; hỏi thời gian sạc AC nhưng nhận thời gian sạc tiêu chuẩn chưa xác thực phương pháp AC. Đây là lỗi hiểu điều kiện/ghép fact/câu trả lời, không được giải quyết chỉ bằng retrieval tốt hơn.
7. Trong lượt kiểm hiện tại, 12/12 test gốc và 62/62 acceptance offline đạt. `WORK_STATUS.md` trước đó ghi 37/37 golden live đạt ở lượt chạy cũ; chưa chạy lại live trong lượt rà này. Các kết quả pass chứng minh tập ca đã kiểm, chưa chứng minh chất lượng trên câu hỏi mới. Chưa có benchmark độc lập đủ rộng về độ đúng nguồn, từ chối đúng, độ trễ và chi phí.

### Các hướng có thể làm

| Hướng | Tác động mong đợi | Giới hạn/điều kiện |
| --- | --- | --- |
| **A. Củng cố QueryFrame và fact matching (ưu tiên cao)** | Giữ giá trị, đoạn chứng cứ và độ chắc của xe, địa phương, loại giá, loại/phương pháp sạc, phủ định; chỉ dùng fact khớp mọi điều kiện. Sửa trực tiếp các lỗi giá vùng và sạc AC. | Không vá bằng danh sách câu/xe cụ thể. Nếu slot mơ hồ hoặc nguồn thiếu thì hỏi lại hay trả thiếu chứng cứ. |
| **B. Sửa chính sách FAQ và câu an toàn (ưu tiên cao)** | FAQ chỉ lưu mẫu công khai tạo từ slot được cho phép; không lưu nguyên lời người dùng hoặc hồ sơ. Câu an toàn bám chủ đề thật và phân biệt nguồn trực tiếp với đoạn chỉ liên quan. | Cần kiểm kê/xử lý các mục FAQ cũ có thể chứa câu gốc trước khi tái sử dụng; không xóa dữ liệu hiện có một cách im lặng. |
| **C. Đo và điều chỉnh vai trò Jev/writer** | Hòa giải intent parser/Jev theo chứng cứ từng trường thay vì ghi đè toàn bộ. Đo đối chứng xem Jev và writer cải thiện intent, câu trả lời, chi phí và độ trễ đến đâu; dùng `selected_fact_ids` có kiểm chứng hoặc bỏ lượt model không tạo giá trị. | Giữ lựa chọn hiện tại là Jev đi qua mỗi lượt live cho đến khi người dùng quyết định đổi; không suy hiệu quả từ việc API được gọi hay từ pass fixture. |
| **D. Thử embedding hoặc hybrid retrieval** | Có thể tăng khả năng tìm FAQ/đoạn nguồn khi diễn đạt khác chữ hoặc sai chính tả nhẹ. | Chỉ dùng để lấy ứng viên; embedding không xác minh xe, địa phương, phủ định, sạc nhanh/thường, source version hoặc bảo vệ PII. Chỉ thêm sau benchmark query-source tiếng Việt có nhãn. |
| **E. Rà gợi ý xe và các giới hạn vận hành** | Tránh mặc định ưu tiên `school_urban` chỉ vì người dùng là học sinh; hiệu chỉnh top-k, ngưỡng và timeout theo số đo thật. | Không biến mọi hằng số thành cấu hình khi chưa có nhu cầu; giữ các ràng buộc đã chọn như Data v4 chỉ đọc và TTL FAQ 30 ngày. |

### Thứ tự và tiêu chí kiểm chứng đề xuất

1. Tạo tập câu hỏi tiếng Việt mới, không dùng để viết quy tắc; ghi nhãn intent/slot, đáp án hoặc lý do thiếu chứng cứ, source ID đúng. Thêm test tái hiện cho ba lỗi fact/safety và ca FAQ lưu hồ sơ; giữ các test hiện có.
2. Đo baseline CLI trên tập mới, sau đó sửa A và B theo nguyên nhân chung. Kiểm lại chuỗi hội thoại/FAQ nhiều lượt và nội dung SQLite, không chỉ một câu độc lập.
3. Chạy lại test gốc, acceptance offline và một nhóm live đại diện. Đo đối chứng C; chỉ triển khai D khi sai sót tìm nguồn vẫn đáng kể sau khi các điều kiện đã được bảo vệ.
4. Trước khi ghép vào app, chạy tập holdout chưa dùng để sửa code; không có khẳng định fact sai điều kiện hoặc rò hồ sơ vào FAQ. Ghi tỷ lệ đúng intent/slot, đúng nguồn, mức trả lời trực tiếp, tỷ lệ từ chối đúng, độ trễ và chi phí thực đo, không tự điền kết quả dự kiến.

- **Việc đã hoàn thành:** tổng hợp hiện trạng, giới hạn và hướng cải thiện dựa trên code cùng các ca đã kiểm chứng; bổ sung mục này vào `WORK_STATUS.md`.
- **Việc đang làm:** bàn giao tài liệu trạng thái để người dùng chọn hướng; chưa triển khai các hướng trên.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` trong lượt này. Không sửa code CLI, test, catalog, `.env` hoặc FAQ SQLite đang dùng.
- **Quyết định quan trọng:** ưu tiên chất lượng fact/nguồn và riêng tư trước khi tăng độ phức tạp retrieval; mọi công cụ mới cần chứng minh lợi ích trên câu hỏi chưa dùng để phát triển.
- **Lỗi/vấn đề còn tồn tại:** các lỗi ở mục hiện trạng vẫn còn trong runtime; chưa có benchmark độc lập, chưa xác nhận lại live trong lượt này.
- **Bước tiếp theo cần làm:** nếu bắt đầu triển khai, thực hiện bước 1 và đo baseline trước, rồi sửa các lỗi ưu tiên cao theo từng nhóm nguyên nhân.

## Tạo file FAQ memory để xem trực tiếp (2026-10-10)

- **Mục tiêu hiện tại:** tạo FAQ SQLite mặc định của `chat_cli_lab` và một bản Markdown đọc được để người dùng xem nội dung lưu.
- **Việc đã hoàn thành:** chạy offline câu thử có nguồn “Xe Amio S2 giá bao nhiêu?” bằng DB mặc định; CLI tạo `chat_cli_lab/state/faq.sqlite3` và lưu 1 FAQ grounded. Xuất đúng nội dung hiện có thành `chat_cli_lab/state/faq_view.md`, gồm câu chuẩn hóa, intent, trạng thái, lượt hỏi, thời hạn, source ID và nội dung trả lời. Không gọi API live hoặc đọc `.env`.
- **Việc đang làm:** bàn giao hai đường dẫn để người dùng xem. Bản Markdown là ảnh chụp tại thời điểm xuất, không tự cập nhật khi DB đổi; SQLite mới là kho FAQ CLI tiếp tục sử dụng.
- **File đã sửa/tạo:** tạo `chat_cli_lab/state/faq.sqlite3` và `chat_cli_lab/state/faq_view.md`; cập nhật `WORK_STATUS.md`. Không sửa runtime, test hoặc Data v4.
- **Quyết định quan trọng:** dùng một câu hỏi sản phẩm không có dữ liệu cá nhân để minh họa; giữ FAQ SQLite ở đường dẫn mặc định của CLI. Không tự động xuất raw FAQ sau mọi lượt vì nhánh FAQ hiện còn khả năng lưu hồ sơ phiên vào câu chuẩn hóa.
- **Lỗi/vấn đề còn tồn tại:** bản Markdown không tự đồng bộ; nội dung FAQ tương lai có thể chứa hồ sơ nếu người dùng nhập câu riêng tư trước khi sửa chính sách lưu FAQ. Lỗi này đã được ghi trong mục audit và chưa được khắc phục.
- **Bước tiếp theo cần làm:** người dùng xem `faq_view.md`; khi cần xem các mục mới, xuất lại từ SQLite hoặc bổ sung lệnh export sau khi hoàn thiện chính sách riêng tư của FAQ.

## Tự cập nhật file xem FAQ sau mỗi lần chạy (2026-10-10)

- **Mục tiêu hiện tại:** để người dùng mở một file Markdown và thấy FAQ hiện tại khi CLI chạy với DB lưu trên đĩa, không phải xuất thủ công sau từng lượt.
- **Việc đã hoàn thành:** `FAQStore` tự tạo file `<tên_db>_view.md` cạnh SQLite lúc mở DB, cập nhật sau `save`, `touch` và `prune`; ghi qua file tạm rồi thay thế để tránh bản xem dang dở. DB mặc định dùng `state/faq_view.md`. README giải thích cách xem và trường hợp `--db :memory:` không tạo file. Thêm test lưu/dùng lại/mở lại/dọn FAQ: test gốc 13/13, acceptance offline 62/62 đạt. Smoke với DB mặc định trả `faq_hit` và `faq_view.md` tự cập nhật số lượt của mục Amio S2 từ 1 lên 2.
- **Việc đang làm:** bàn giao đường dẫn và cách chạy cho người dùng; chưa gọi API live trong lượt này.
- **File đã sửa/tạo:** `chat_cli_lab/storage.py`, `chat_cli_lab/README.md`, `chat_cli_lab/tests/test_storage_view.py`, `WORK_STATUS.md`; cập nhật tự động `chat_cli_lab/state/faq_view.md` và `faq.sqlite3` trong thư mục state đã ignore.
- **Quyết định quan trọng:** SQLite vẫn là dữ liệu gốc, Markdown là bản xem tự sinh; không sửa Markdown để đổi FAQ. `:memory:` vẫn hoàn toàn tạm thời và không xuất file. Bản xem chỉ nằm local trong `state/` đã ignore bởi Git.
- **Lỗi/vấn đề còn tồn tại:** chính sách FAQ hiện còn có thể lưu câu hỏi mở chứa hồ sơ vào `canonical_question`; bản xem sẽ phản ánh đúng nội dung DB đó. Chưa sửa privacy logic hoặc kiểm thử live sau thay đổi file xem; không có lý do kỳ vọng ảnh hưởng logic trả lời.
- **Bước tiếp theo cần làm:** người dùng chạy CLI không truyền `--db :memory:` và mở `chat_cli_lab/state/faq_view.md`; mỗi FAQ mới hoặc hit sẽ tự hiện trong file. Sửa chính sách lưu hồ sơ trước khi dùng dữ liệu cá nhân trong CLI.

## Xác nhận cách chạy online của chat_cli_lab (2026-10-10)

- **Mục tiêu hiện tại:** hướng dẫn người dùng chạy CLI ở chế độ live kết nối AI.
- **Việc đã hoàn thành:** kiểm tra `run.ps1`, `main.py`, `providers.py` và xác nhận sáu biến cấu hình live có giá trị trong `.env` mà không đọc/in khóa. Chạy `run.ps1 -Mode live 'Xe Amio S2 giá bao nhiêu?'` qua kết nối mạng được cấp: lệnh thoát mã 0, nhận câu trả lời có nguồn Data v4. Lần thử trong sandbox mặc định thất bại vì DNS của cả hai domain API không phân giải được; thử qua kết nối được cấp đã thành công.
- **Việc đang làm:** bàn giao lệnh chạy tương tác nhiều lượt cho người dùng.
- **File đã sửa/tạo:** chỉ cập nhật `WORK_STATUS.md`; CLI có thể tự cập nhật `chat_cli_lab/state/faq.sqlite3` và `faq_view.md` khi chạy.
- **Quyết định quan trọng:** dùng cấu hình `.env` hiện có, không đưa khóa API ra màn hình và không thay đổi provider hoặc logic trả lời.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy lại toàn bộ golden live trong lượt này; kết quả trên chỉ xác nhận một câu hỏi online. Chế độ live vẫn có các giới hạn chất lượng đã ghi ở trên.
- **Bước tiếp theo cần làm:** người dùng chạy `cd 'C:\Users\DELL\Desktop\VinUni\P-148\chat_cli_lab'` rồi `.\run.ps1 -Mode live`, nhập câu hỏi ở dấu nhắc `Bạn:` và dùng `/quit` để thoát.

## Sửa gợi ý xe theo hồ sơ bổ sung nhiều lượt (2026-10-10)

- **Mục tiêu hiện tại:** xử lý ca live người dùng gửi “giới thiệu vài xe”, rồi bổ sung “18 tuổi với mức 8tr nhày 5km” và “hạn mức 8tr” nhưng CLI trả lời không hiểu.
- **Việc đã hoàn thành:** parser nhận thêm câu giới thiệu xe, ngân sách độc lập, tuổi, quãng đường ngày đứng trước số km và lỗi gõ một ký tự ở từ “ngày” trong ngữ cảnh km. `ChatLab` giữ tuổi/ngân sách/quãng đường trong phiên, dùng thông tin bổ sung để lọc lại sau gợi ý, gửi cờ ngữ cảnh gợi ý tới Jev, và không để confidence thấp của Jev chặn dữ liệu hồ sơ đã trích rõ. Câu “dưới 10tr” sau hỏi giá vẫn so với xe hiện tại; “hạn mức 8tr” sau gợi ý cập nhật ngân sách gợi ý. Khi ngân sách 8 triệu không có xe khớp, đáp án nói rõ các điều kiện đã dùng. Câu mở đầu gợi ý không còn diễn đạt “theo chưa có...”. README ghi cách bổ sung hồ sơ. Sau khi người dùng cho phép gửi dữ liệu mẫu, chạy đúng chuỗi live qua API với SQLite bộ nhớ: 3 lượt đều xử lý, Jev được gọi mỗi lượt, lượt hồ sơ có confidence 0,39 nhưng kết quả không còn `jev_uncertain`.
- **Việc đang làm:** bàn giao bản sửa và nhắc người dùng khởi động lại CLI đang mở để nạp code mới.
- **File đã sửa/tạo:** `chat_cli_lab/parse.py`, `chat_cli_lab/logic.py`, `chat_cli_lab/tests/test_flow.py`, `chat_cli_lab/README.md`, `WORK_STATUS.md`. Không sửa catalog, `.env` hoặc dữ liệu FAQ mặc định; kiểm thử dùng SQLite bộ nhớ.
- **Quyết định quan trọng:** Jev vẫn được gọi mỗi lượt live; nhãn thấp không chặn cập nhật hồ sơ có slot tường minh trong phiên. Tuổi được ghi nhận nhưng không dùng để kết luận điều kiện lái xe; gợi ý vẫn lọc bằng fact giá/tầm hoạt động trong Data v4. Hồ sơ gợi ý không vào FAQ chung.
- **Lỗi/vấn đề còn tồn tại:** test gốc 17/17 và acceptance offline 62/62 đạt; chuỗi tương tác offline và live với API thực tế đều cho kết quả đúng kỳ vọng. Chưa chạy lại toàn bộ 37 golden live sau thay đổi này. Những lỗi fact/FAQ privacy đã audit ở trên vẫn chưa sửa.
- **Bước tiếp theo cần làm:** người dùng gõ `/quit` ở CLI đang mở rồi chạy lại `.\run.ps1 -Mode live` để nạp bản sửa. Tiếp tục sửa các lỗi fact/FAQ theo kế hoạch riêng khi được yêu cầu.

## Khôi phục vai trò AI viết theo luồng đã chốt (2026-10-10)

- **Mục tiêu hiện tại:** sửa `chat_cli_lab` để Jev điều hướng, code tìm và kiểm fact Data v4, model viết đáp án mới từ chứng cứ đã chọn, kiểm đầu ra rồi mới lưu FAQ; thiếu fact thì nói rõ thiếu dữ liệu.
- **Việc đã hoàn thành:** đối chiếu `docs/ai-chat-logic-proposal.md` mục 1, 2 và bước 8 với runtime. Xác nhận `WriterClient.plan` trước đây chỉ trả câu chuẩn hóa/ID và `logic.py` bỏ qua `selected_fact_ids`. Đã thay bằng `WriterClient.compose`: sau Jev và code chọn chứng cứ, một lượt model viết nhận từng phần trả lời có source ID, trả JSON `answer_parts`. Code kiểm đủ ID/thứ tự, số liệu tương đương, tên xe, từ điều kiện và từ nội dung; tự gắn citation gốc, thêm lại tên xe từ fact nếu model bỏ ở một phần, fallback câu mẫu khi kiểm lỗi. Nội dung qua kiểm được cập nhật vào FAQ grounded đủ điều kiện mà không tăng hit_count; FAQ hit không gọi writer. `--trace` hiện trạng thái writer. Câu không có fact trực tiếp không gửi cho writer để tự đoán. Test gốc 26/26 và acceptance offline 62/62 đạt. Live public: câu giá, gợi ý xe và câu hai ý giá/sạc đều gọi Jev và writer; cuối cùng câu hai ý có `writer.called=true`, `writer.applied=true` và hai citation đúng nguồn.
- **Việc đang làm:** bàn giao kết quả và hướng dẫn khởi động lại CLI để nạp code mới.
- **File đã sửa/tạo:** `chat_cli_lab/composition.py` (mới), `providers.py`, `logic.py`, `storage.py`, `main.py`, `README.md`, `tests/test_composition.py` (mới), `tests/test_flow.py`, `acceptance/test_target_behavior.py`, `acceptance/test_invariants.py`, `WORK_STATUS.md`. Không sửa golden cases, Data v4 hay `.env`.
- **Quyết định quan trọng:** bám bản thiết kế đã chốt: Jev mỗi lượt, code chọn fact/nguồn và tính toán, model viết ở cache miss có chứng cứ, bộ kiểm tra bảo thủ trước khi hiển thị/lưu FAQ; thiếu fact thì nói thiếu dữ liệu. Không nhận source ID hoặc fact mới từ model. Các nhánh định tính/safety thiếu chứng cứ vẫn dùng lời giới hạn do code kiểm.
- **Lỗi/vấn đề còn tồn tại:** bộ kiểm tra từ/số/xe không chứng minh được mọi quan hệ ngữ nghĩa tổng quát; vì vậy chỉ cho model diễn đạt rất gần phần chứng cứ, có thể trả lại câu mẫu khi diễn đạt khác nhiều. Chưa chạy lại toàn bộ 37 golden live trên bản mới. Các lỗi fact matching và FAQ privacy đã audit ở trên vẫn chưa sửa; AI viết không giải quyết chúng.
- **Bước tiếp theo cần làm:** người dùng gõ `/quit` rồi chạy lại `.\run.ps1 -Mode live --trace` để thấy `Model viết: {called, applied}`. Khi tiếp tục nâng chất lượng, chạy holdout/37 golden live và sửa fact matching/FAQ privacy riêng theo các mục trên.

## Sửa ca shipper 100 km/ngày và thông tin tổng quan Evo (2026-10-10)

- **Mục tiêu hiện tại:** xử lý hai ca CLI live do người dùng cung cấp: “tôi là shiper ngày 100 cay xe nào phù hợp” bị chặn ở `jev_uncertain`, và “thông tin xe evo” rơi vào `other` nên in đoạn RAG thô.
- **Việc đã hoàn thành:** parser nhận `cây` là km khi đi cùng số và ngữ cảnh mỗi ngày, sửa `shiper` thành `shipper` qua bộ sửa lỗi từ vựng chung và nhận bối cảnh `giao hàng` trong phiên. Một yêu cầu gợi ý xe có quãng đường ngày rõ ràng được xử lý dù nhãn loại tin nhắn Jev dưới ngưỡng; Jev vẫn được gọi và trace ghi `rule_override`. Lọc xe từ fact giá/tầm công bố của Data v4, hiện rõ ngưỡng tầm công bố và giới hạn về quãng đường thực tế. Ý định `overview` mới cho câu hỏi về mẫu xe cụ thể: lấy giá mua gồm pin, tầm công bố, thời gian sạc tiêu chuẩn và tốc độ tối đa khi từng fact có nguồn; không dùng đoạn RAG liên quan làm đáp án. Jev có thêm nhãn `overview`; model viết được gọi với các fact đã chọn và vẫn qua bộ kiểm. FAQ tổng quan dùng câu chuẩn hóa không chứa lời hỏi gốc. Test gốc 30/30, acceptance offline 62/62 đạt; smoke offline cho đúng hai câu và test live giả lập Jev/model viết đã qua. Một lượt API live với câu Evo công khai xác nhận Jev trả `overview`, giá/tầm/sạc/tốc độ kèm nguồn; model viết được gọi nhưng đề xuất đầu không qua bộ kiểm điều kiện, nên runtime dùng câu mẫu an toàn. Gọi lại riêng writer cho bốn fact công khai cho thấy nó chép lại đủ cả bốn phần và đều qua kiểm.
- **Việc đang làm:** bàn giao bản sửa, chờ người dùng khởi động lại CLI đang mở để nạp code mới.
- **File đã sửa/tạo:** `chat_cli_lab/parse.py`, `logic.py`, `providers.py`, `tests/test_flow.py`, `README.md`, `WORK_STATUS.md`. Không sửa Data v4, `.env` hoặc FAQ SQLite mặc định; test dùng SQLite bộ nhớ.
- **Quyết định quan trọng:** nghề giao hàng chỉ là ngữ cảnh diễn đạt, chưa là bằng chứng một xe đáp ứng ca làm thực tế. Danh sách cho 100 km/ngày hiện lọc ở tầm công bố từ 130 km theo hệ số dự phòng cấu hình 1,3; không cam kết quãng đường thực tế. Ngoại lệ confidence thấp chỉ áp dụng cho câu gợi ý có quãng đường ngày tường minh hoặc câu tổng quan nêu rõ xe.
- **Lỗi/vấn đề còn tồn tại:** chưa gửi câu shipper/100 km cá nhân qua API thật và chưa chạy lại toàn bộ 37 golden live; khả năng nhận diện ngôn ngữ tự nhiên vẫn chưa bao phủ mọi cách viết. Model viết có thể đưa ra cách diễn đạt không qua bộ kiểm và khi đó CLI dùng câu mẫu có nguồn; lượt live Evo vừa chạy đã xảy ra fallback này. Lỗi fact matching và FAQ privacy khác trong phần audit trước vẫn còn; bộ kiểm lời model không chứng minh đầy đủ mọi quan hệ ngữ nghĩa.
- **Bước tiếp theo cần làm:** thoát CLI bằng `/quit`, chạy lại `.\run.ps1 -Mode live --trace`, thử hai câu trên. Sau đó kiểm thử live đại diện/holdout và xử lý các lỗi fact matching, FAQ privacy còn ghi trong audit.

## Giải thích luồng CLI và vai trò thực tế của Jev (2026-10-10)

- **Mục tiêu hiện tại:** viết lại logic `chat_cli_lab` và cách Jev hoạt động theo code thực tế để người dùng đọc được một mạch, hiểu vì sao trace có nhãn khác kết quả xử lý.
- **Việc đã hoàn thành:** đọc lại `logic.py`, `parse.py`, `providers.py`, `data_source.py`, `storage.py` và ngưỡng cấu hình; tạo `chat_cli_lab/LOGIC_AND_JEV.md` gồm sơ đồ một lượt, bảng trách nhiệm, input/output Jev, quy tắc ghép nhãn với parser, ngoại lệ confidence, FAQ, chọn fact, model viết, hai ví dụ shipper/Evo, ý nghĩa trace và điểm kiến trúc còn gây rối. README dẫn đến tài liệu mới. Tài liệu phân biệt hiện trạng chạy được với hướng đơn giản hóa chưa triển khai, và nêu dữ liệu nào được gửi ra API live.
- **Việc đang làm:** bàn giao tài liệu cho người dùng; không thay đổi logic runtime trong lượt này.
- **File đã sửa/tạo:** tạo `chat_cli_lab/LOGIC_AND_JEV.md`; sửa `chat_cli_lab/README.md` và `WORK_STATUS.md`. Không sửa Data v4, provider key, FAQ SQLite hoặc test.
- **Quyết định quan trọng:** mô tả Jev là bộ gán nhãn/chọn FAQ ứng viên, không gọi nó là bộ viết câu trả lời hay nguồn fact; chỉ mô tả `needs_clarification` theo tác dụng hiện tại là chặn FAQ. Nêu rõ parser có thể ghi đè intent và message type của Jev, còn confidence được kiểm trước bước ghép.
- **Lỗi/vấn đề còn tồn tại:** luồng hai lớp phân loại và ngoại lệ confidence vẫn phức tạp; tài liệu chỉ giải thích, chưa tái thiết kế. Các giới hạn fact matching, FAQ privacy và model viết đã ghi ở các mục trước vẫn còn. Không chạy lại test vì lượt này chỉ thay đổi Markdown.
- **Bước tiếp theo cần làm:** người dùng đọc `chat_cli_lab/LOGIC_AND_JEV.md`; nếu muốn đơn giản hóa runtime, thống nhất hợp đồng parser/Jev và một bước hợp nhất quyết định rồi mới sửa code và kiểm thử trên tập câu hỏi độc lập.

## Chỉnh lại quyền quyết định ý định của Jev (2026-10-10)

- **Mục tiêu hiện tại:** theo xác nhận mới của người dùng, `parse.py` chỉ tách điều kiện kiểm chứng được; Jev quyết định ý định trong live. Nếu Jev thiếu tin cậy hoặc không có ý định, model AI diễn giải nhãn rồi code mới tra Data v4.
- **Việc đã hoàn thành:** đối chiếu thiết kế `docs/ai-chat-logic-proposal.md` với runtime; bỏ phân loại intent/message type khỏi `parse.py`, chỉ giữ slot kiểm lại được. Chuyển quy tắc phân loại cũ sang `offline_rules.py` và chỉ dùng ở offline. Live luôn gọi Jev; dùng nhãn Jev nếu đủ rõ, còn khi confidence thấp, thiếu intent cần thiết hoặc Jev báo cần làm rõ thì gọi `WriterClient.interpret()` để lấy nhãn JSON có kiểu; code kiểm whitelist nhãn trước khi tra Data v4. Không nhận fact/xe/giá từ AI diễn giải. Trace tách `Jev gốc`, `Nhãn dùng` và nguồn quyết định `jev`/`ai_interpretation`; model viết fact là bước riêng. Thêm nhãn `spec` cho Jev. Cập nhật tài liệu logic, README và đánh dấu bản đề xuất gốc là tài liệu tham chiếu thay vì runtime. Test gốc 33/33, acceptance offline 62/62 đạt. API live với câu Evo công khai: Jev thật chọn `overview`, writer được áp dụng; test Jev giả lập thiếu nhãn + AI thật diễn giải `overview` rồi code trả bốn fact Evo có nguồn.
- **Việc đang làm:** bàn giao bản sửa; CLI đang mở của người dùng cần khởi động lại để nạp code mới.
- **File đã sửa/tạo:** `chat_cli_lab/parse.py`, `offline_rules.py` (mới), `logic.py`, `providers.py`, `main.py`, `tests/test_flow.py`, `tests/test_composition.py`, `acceptance/test_target_behavior.py`, `README.md`, `LOGIC_AND_JEV.md`, `docs/ai-chat-logic-proposal.md`, `WORK_STATUS.md`. Không sửa Data v4, `.env` hoặc FAQ SQLite mặc định; test dùng SQLite bộ nhớ.
- **Quyết định quan trọng:** giữ trích xuất slot bằng code để ngăn đổi số/xe/điều kiện; Jev hoặc AI dự phòng chọn intent live. Greeting/profile có `message_type` Jev rõ có thể xử lý dù không có intent sản phẩm. Nhánh AI diễn giải bỏ qua FAQ ứng viên Jev của lượt đó; sau khi chọn nhãn mới tra Data v4.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy API thật với đúng câu shipper/100 km cá nhân và chưa chạy lại toàn bộ 37 golden live. Nếu Jev gán intent sai nhưng rất tự tin, code vẫn đi theo nhãn Jev; AI diễn giải chỉ trả nhãn, không bổ sung slot mà parser bỏ lỡ. Fact matching, FAQ privacy và giới hạn bộ kiểm model viết đã ghi ở các mục trước vẫn còn.
- **Bước tiếp theo cần làm:** người dùng thoát CLI bằng `/quit`, chạy lại `.\run.ps1 -Mode live --trace` để xem `Nhãn dùng: source=jev` hoặc `source=ai_interpretation`. Sau đó đo tập câu hỏi độc lập, đặc biệt Jev tự tin nhưng sai intent và cách viết slot mới, trước khi mở rộng luồng.

## Sửa ca sinh viên và so sánh Amio/Amio S (2026-10-10)

- **Mục tiêu hiện tại:** sửa trace live người dùng vừa cung cấp: xác nhận hồ sơ rỗng sau “tôi là sinh viên”, không giữ được bối cảnh sinh viên ở lượt gợi ý, và so sánh hai xe bị hiểu thành một thông số không được nêu.
- **Việc đã hoàn thành:** đọc trạng thái, code hiện tại và trace; xác định `parse.py` chưa có slot sinh viên, nhánh `profile` in xác nhận rỗng, và `spec` với `attribute=None` báo thiếu dữ liệu sai ngữ cảnh. Thêm `university_student` tách khỏi `student` học sinh, ghi nhận trong phiên và nhắc lại khi gợi ý; nếu nhãn profile mà không có slot cụ thể thì hỏi thêm. Thêm intent `comparison` cho Jev, AI diễn giải và offline; nhánh so sánh chỉ dùng cặp fact đủ nguồn ở cả hai xe, cùng cấu hình pin nếu so tầm công bố, rồi nêu điểm khác/giống. Nếu intent `spec` nhưng không có attribute, CLI hỏi thông số nào thay vì báo thiếu fact. Test gốc 36/36 và acceptance offline 62/62 đạt. API live với câu công khai `Amio khác Amio S như nào` dùng SQLite bộ nhớ: Jev thật thiếu intent, AI diễn giải chọn `comparison`, code trả khác nhau ở sạc 4.5/6 giờ và tốc độ 30/25 km/h, giống ở giá 11,600,000 VNĐ và tầm 65 km, có nguồn cho từng ý. Test ba lượt dùng Jev/AI giả lập xác nhận bối cảnh sinh viên được giữ qua gợi ý và so sánh.
- **Việc đang làm:** bàn giao bản sửa; người dùng cần khởi động lại phiên CLI đang mở để nạp code mới.
- **File đã sửa/tạo:** `chat_cli_lab/parse.py`, `offline_rules.py`, `providers.py`, `logic.py`, `tests/test_flow.py`, `tests/test_composition.py`, `README.md`, `LOGIC_AND_JEV.md`, `WORK_STATUS.md`. Không sửa Data v4, `.env` hoặc FAQ SQLite mặc định.
- **Quyết định quan trọng:** Jev/AI vẫn chọn intent trong live; parser chỉ tách hồ sơ rõ ràng. Không đồng nhất sinh viên với học sinh vì Data v4 dùng cờ học sinh để xếp hạng nhóm xe khác. Mỗi khẳng định so sánh cần fact và nguồn của cả hai xe; lời model viết chỉ được dùng khi qua bộ kiểm.
- **Lỗi/vấn đề còn tồn tại:** lượt so sánh live gọi model viết nhưng bản diễn đạt không qua bộ kiểm `writer omitted content from the evidence`, nên câu mẫu có nguồn của code được hiển thị (`called=true`, `applied=false`). Câu cá nhân “tôi là sinh viên” mới kiểm với Jev/AI giả lập, chưa gửi qua API thật. Chưa chạy lại toàn bộ 37 golden live; các giới hạn fact matching và FAQ privacy ghi ở trên vẫn còn.
- **Bước tiếp theo cần làm:** thoát CLI bằng `/quit`, chạy lại `.\run.ps1 -Mode live --trace` và thử ba lượt. Sau đó đo tập golden live/holdout và cải thiện tỷ lệ model viết qua kiểm dựa trên câu thực tế, không nới bộ kiểm khi chưa có chứng cứ.

## Sửa câu hỏi liệt kê các mẫu Evo (2026-10-10)

- **Mục tiêu hiện tại:** câu live “các loại xe evo” phải liệt kê các mẫu mang tên Evo trong Data v4 thay vì trả thông số riêng của Evo.
- **Việc đã hoàn thành:** đọc `WORK_STATUS.md`, kiểm code và Data v4. Catalog có bảy mẫu đang hoạt động mang tiền tố tên Evo: Evo, Evo Grand, Evo Grand Limited, Evo Grand Lite, Evo Grand Premia, Evo Lite, Evo Lite Neo. Trace cũ cho thấy Jev thiếu intent, AI dự phòng chọn `overview`; code vì vậy chỉ trả thông số của Evo. Đã thêm intent `variants` cho Jev/AI dự phòng, nhánh tra các mẫu đang hoạt động có tên bằng hoặc bắt đầu bằng tên mẫu gốc trong Data v4, nguồn sản phẩm cho từng tên và trạng thái ngữ cảnh nhiều xe để câu `xe này` kế tiếp phải làm rõ. Offline có quy tắc chọn intent riêng để chạy không cần API. Đã bỏ ví dụ Evo cụ thể khỏi prompt Jev/AI sau phản hồi người dùng về fix cứng. Test gốc 38/38, acceptance offline 62/62 đạt. Hai lượt API live với câu công khai `các loại xe evo` và SQLite bộ nhớ đều cho Jev chọn `variants` (confidence 0,92 rồi 0,94), liệt kê bảy mẫu với bảy nguồn; model viết được gọi và áp dụng.
- **Việc đang làm:** bàn giao bản sửa và giải thích rõ phần nào là quy tắc cố định; phiên CLI đang mở cần khởi động lại để nạp code.
- **File đã sửa/tạo:** `chat_cli_lab/data_source.py`, `providers.py`, `offline_rules.py`, `logic.py`, `tests/test_flow.py`, `tests/test_composition.py`, `README.md`, `LOGIC_AND_JEV.md`, `WORK_STATUS.md`. Không sửa Data v4, `.env` hoặc FAQ SQLite mặc định.
- **Quyết định quan trọng:** không fix cứng bảy tên Evo hay câu trả lời riêng cho Evo; danh sách và nguồn đọc từ Data v4. `variants` vẫn là một nhãn tác vụ cố định, còn quan hệ nhóm mẫu hiện suy từ tiền tố tên; mô tả câu trả lời là “các mẫu mang tên...” thay vì khẳng định họ sản phẩm chính thức.
- **Lỗi/vấn đề còn tồn tại:** Data v4 chưa có trường định nghĩa quan hệ dòng xe/phiên bản, nên quy tắc tiền tố tên có thể gom sai hoặc bỏ sót ở tên khác. Việc mở thêm intent cho từng dạng câu hỏi mới cũng là giới hạn kiến trúc; chưa có benchmark độc lập xác định bộ nhãn Jev bao phủ các cách hỏi thực tế. Chưa chạy lại toàn bộ 37 golden live.
- **Bước tiếp theo cần làm:** nếu muốn bỏ hướng mở rộng nhãn từng ca, thiết kế một QueryFrame tổng quát do AI/Jev chọn tác vụ và điều kiện có kiểu, kiểm tra bằng tập câu hỏi mới rồi mới thay runtime; bổ sung quan hệ họ xe vào dữ liệu chuẩn khi có nguồn chính thức. Không suy quan hệ họ xe từ tiền tố như một fact của hãng.

## Lập kế hoạch chuyển Jev thành cổng xét FAQ (2026-10-10)

- **Mục tiêu hiện tại:** lập kế hoạch chi tiết, chia nhỏ và kiểm chứng từng bước cho `chat_cli_lab`: Jev chỉ xét FAQ ứng viên; FAQ miss do AI hiểu câu hỏi, code tra Data v4, AI viết đáp án từ chứng cứ, rồi code kiểm và lưu FAQ an toàn.
- **Việc đã hoàn thành:** đọc lại trạng thái, proposal gốc và runtime `storage.py`, `providers.py`, `logic.py`, `composition.py` cùng acceptance. Tạo `chat_cli_lab/PLAN_FAQ_GATE_AI.md` gồm hợp đồng đích, tám bước tuần tự, file dự kiến, điều kiện hoàn thành, cách đo và điểm dừng sau mỗi bước. Nêu rõ hiện tại `candidates()` còn phụ thuộc intent; Jev đang phân loại intent; câu chuẩn phần lớn do code tạo; FAQ cũ có thể chứa hồ sơ. Chưa sửa runtime hoặc test.
- **Việc đang làm:** bàn giao kế hoạch cho người dùng xem; chưa bắt đầu Bước 1.
- **File đã sửa/tạo:** tạo `chat_cli_lab/PLAN_FAQ_GATE_AI.md`; cập nhật `WORK_STATUS.md`. Không sửa Data v4, FAQ SQLite, `.env`, code hoặc test.
- **Quyết định quan trọng:** triển khai một bước mỗi lần và cập nhật trạng thái trước khi tiếp; FAQ hit phải qua Jev và kiểm điều kiện/nguồn/TTL bằng code. Đề xuất bỏ lượt Jev khi không có FAQ ứng viên vì nó chỉ có nhiệm vụ xét FAQ; đây là thay đổi so với quyết định cũ mọi lượt đi qua Jev và đã được ghi rõ trong kế hoạch. AI ở FAQ miss không được trả lời từ trí nhớ mà phải chờ chứng cứ Data v4.
- **Lỗi/vấn đề còn tồn tại:** đây mới là kế hoạch; chưa có baseline hiện tại hay kiểm thử chuyển kiến trúc. Cần kiểm kê FAQ cũ trước khi dùng lại, đánh giá retrieval/độ đúng và đo độ trễ/chi phí trên tập câu hỏi chưa dùng để phát triển.
- **Bước tiếp theo cần làm:** bắt đầu Bước 1 trong kế hoạch: chốt schema `FAQDecision`/`QueryFrame`, bộ ca đánh giá và baseline read-only; sau đó báo kết quả và dừng trước Bước 2.

## Làm rõ điều kiện `-20km/h` trong kế hoạch (2026-10-10)

- **Mục tiêu hiện tại:** xác định Jev hay thành phần nào chịu trách nhiệm hiểu một điều kiện số/đơn vị mơ hồ như `-20km/h` trong luồng đề xuất.
- **Việc đã hoàn thành:** kiểm code hiện tại: `parse_message('-20km/h')` giữ nguyên chuỗi trong `normalized_message` nhưng không trích `attribute`, `daily_km` hoặc điều kiện tốc độ. Làm rõ Jev chỉ xét FAQ ứng viên; AI planner đề xuất ý nghĩa ở FAQ miss, còn code phải kiểm lại dấu, toán tử, đại lượng, trị số và đơn vị. Bổ sung vào `PLAN_FAQ_GATE_AI.md` schema điều kiện số `{field, operator, value, unit}` và test phân biệt `=20 km/h`, `<20 km/h`, `-20km/h` mơ hồ; chặn FAQ hit khi điều kiện số chưa rõ và yêu cầu hỏi lại.
- **Việc đang làm:** bàn giao giải thích; chưa triển khai bộ trích điều kiện hoặc gọi Jev/API live cho chuỗi này.
- **File đã sửa/tạo:** cập nhật `chat_cli_lab/PLAN_FAQ_GATE_AI.md` và `WORK_STATUS.md`; không sửa runtime, test, Data v4 hay FAQ SQLite.
- **Quyết định quan trọng:** không tự hiểu dấu `-` là “dưới”, không bỏ dấu để thành 20 km/h và không coi số âm là tốc độ tối đa hợp lệ. FAQ tương tự chữ nhưng khác toán tử/đơn vị không được hit.
- **Lỗi/vấn đề còn tồn tại:** khả năng Jev live xử lý đúng chuỗi này chưa được đo; trong thiết kế mới Jev không phải nơi diễn giải điều kiện. `parse.py` hiện chưa nhận điều kiện tốc độ độc lập, nên runtime hiện tại không đảm bảo trả lời đúng câu này.
- **Bước tiếp theo cần làm:** khi thực hiện Bước 1 của kế hoạch, đưa ca số âm/dấu gạch/toán tử tốc độ vào tập đánh giá và hợp đồng QueryFrame trước khi thay code.

## Cập nhật luồng Jev–FAQ–AI và xử lý số tiền theo tham số (2026-10-10)

- **Mục tiêu hiện tại:** cập nhật kế hoạch `chat_cli_lab` theo quyết định mới của người dùng; chưa triển khai runtime.
- **Việc đã hoàn thành:** đọc lại trạng thái, kế hoạch tám bước và điểm nối hiện tại trong `logic.py`, `providers.py`, `storage.py`, `parse.py`. Sửa `chat_cli_lab/PLAN_FAQ_GATE_AI.md` thành mười task tuần tự. Luồng đích cho Jev xét cả FAQ tương đương lẫn `related/unrelated/uncertain`, kể cả khi không có FAQ ứng viên; chỉ từ chối câu rõ ràng ngoài chủ đề, còn câu chưa chắc đi AI. AI hiểu câu mới thành QueryFrame có kiểu, code kiểm và tra Data v4, AI viết từ chứng cứ, code kiểm đáp án. Câu chưa rõ ý giữ chờ làm rõ trong phiên, không lưu thành FAQ có đáp án. Tách `purchase_budget`, `monthly_income`, `down_payment`, `monthly_payment_limit`; kết quả gợi ý/tính theo tham số không tạo FAQ cho từng con số. Mua trả thẳng cần ngân sách trước khi liệt kê xe; trả góp cần kiểm kê điều khoản Data v4 và không suy điều kiện duyệt vay từ lương. Chưa chạy test vì chỉ sửa tài liệu.
- **Việc đang làm:** bàn giao kế hoạch đã sửa cho người dùng xem; chưa bắt đầu Task 1.
- **File đã sửa/tạo:** sửa `chat_cli_lab/PLAN_FAQ_GATE_AI.md` và `WORK_STATUS.md`. Không sửa code runtime, test, Data v4, `.env` hay FAQ SQLite mặc định.
- **Quyết định quan trọng:** FAQ chỉ chứa Q&A công khai, đã kiểm và có thể dùng lại; câu hỏi mơ hồ và hồ sơ ở phiên; tiền là tham số để code lọc/tính lại. Prompt của AI dùng để hiểu vai trò dữ kiện, không thay bước kiểm số/nguồn và tính toán bằng code. Quyết định Jev mâu thuẫn hoặc chưa chắc không được tự tạo FAQ hit hay từ chối ngoài chủ đề.
- **Lỗi/vấn đề còn tồn tại:** đây là kế hoạch, runtime hiện vẫn cho Jev chọn intent và có thể gợi ý xe khi chưa có ngân sách. Chưa đo baseline, chưa kiểm kê đủ điều khoản trả góp trong Data v4, chưa đánh giá Jev về mức liên quan và từ chối nhầm.
- **Bước tiếp theo cần làm:** khi người dùng yêu cầu triển khai, làm riêng Task 1: chốt schema `FAQDecision`/`QueryFrame`, tập ca tiếng Việt và baseline read-only; báo kết quả rồi dừng trước Task 2.

## Tạo báo cáo đọc lại về flowchart FAQ – Jev – AI (2026-10-10)

- **Mục tiêu hiện tại:** trích flowchart trong kế hoạch và phần giải thích mới nhất thành một file Markdown độc lập để sau này đọc lại khi làm tài liệu.
- **Việc đã hoàn thành:** đọc `WORK_STATUS.md`, đối chiếu flowchart trong `PLAN_FAQ_GATE_AI.md` và các điểm nối runtime hiện tại. Tạo `chat_cli_lab/report_faq.md` với flowchart, giải thích từng nhánh, ví dụ FAQ hit/miss, ngoài chủ đề, câu mơ hồ, ngân sách, lương, thiếu chứng cứ, nơi lưu dữ liệu và ranh giới giữa thiết kế với code hiện tại. Không thay đổi hành vi CLI.
- **Việc đang làm:** bàn giao file báo cáo cho người dùng xem.
- **File đã sửa/tạo:** tạo `chat_cli_lab/report_faq.md`; cập nhật `WORK_STATUS.md`. Không sửa code runtime, test, Data v4, `.env` hoặc SQLite FAQ.
- **Quyết định quan trọng:** giữ flowchart đúng bản kế hoạch hiện hành; đánh dấu ví dụ là hành vi mục tiêu, không trình bày như kết quả chạy thật. Báo cáo dùng để giải thích, còn `PLAN_FAQ_GATE_AI.md` giữ chi tiết mười task triển khai.
- **Lỗi/vấn đề còn tồn tại:** runtime chưa áp dụng đầy đủ luồng mới; chưa đo baseline hoặc kiểm thử triển khai. File báo cáo là ảnh chụp thiết kế ở ngày ghi nhận, cần cập nhật nếu kế hoạch đổi.
- **Bước tiếp theo cần làm:** người dùng đọc `report_faq.md`; khi yêu cầu bắt đầu code, thực hiện riêng Task 1 trong kế hoạch, ghi kết quả rồi dừng trước Task 2.

## Chia kế hoạch thành hồ sơ spec/task/description theo từng phần (2026-10-11)

- **Mục tiêu hiện tại:** từ `PLAN_FAQ_GATE_AI.md` và `report_faq.md`, chia luồng dự kiến thành các phần đủ nhỏ để triển khai lần lượt; mỗi phần có một file spec ngắn, một file task chi tiết và một file description chờ ghi log.
- **Việc đã hoàn thành:** đọc trạng thái và kiểm các điểm nối runtime hiện tại. Tách mười task của kế hoạch thành 17 phần theo thứ tự phụ thuộc: hợp đồng dữ liệu, baseline, FAQ ứng viên, Jev, kiểm FAQ hit, định tuyến, AI QueryFrame, phiên hỏi làm rõ, Data v4 EvidenceBundle, ngân sách mua trả thẳng, trả góp, writer, kiểm đáp án, lưu FAQ, FAQ cũ, đánh giá toàn luồng và dọn code/tài liệu. Tạo 17 file trong mỗi thư mục `spec/`, `task/`, `description/`; spec ghi mục tiêu/đầu ra/phụ thuộc, task ghi việc làm/luồng/ví dụ/kiểm chứng, description hiện chỉ có tiêu đề để chờ log thật. Kiểm 51 file, ba thư mục có cùng 17 tên, tất cả liên kết Markdown tương đối hợp lệ, không thấy dòng dư khoảng trắng. Không chạy test runtime vì chỉ tạo tài liệu.
- **Việc đang làm:** bàn giao cấu trúc để người dùng xem trước khi triển khai phần 01; chưa làm code của phần nào.
- **File đã sửa/tạo:** tạo `chat_cli_lab/spec/*.md`, `chat_cli_lab/task/*.md`, `chat_cli_lab/description/*.md` với 17 mã chung: `01_data_contract`, `02_baseline_cases`, `03_faq_candidates`, `04_jev_decision`, `05_faq_hit_validation`, `06_routing`, `07_queryframe_planner`, `08_clarification_session`, `09_evidence_executor`, `10_budget_recommendation`, `11_installment_policy`, `12_grounded_writer`, `13_answer_validation`, `14_faq_storage`, `15_legacy_faq`, `16_end_to_end_evaluation`, `17_cleanup_and_docs`; cập nhật `WORK_STATUS.md`. Không sửa code runtime, test, Data v4, `.env` hoặc SQLite FAQ.
- **Quyết định quan trọng:** đặt cả ba thư mục dưới `chat_cli_lab`; file cùng mã/tên tạo thành một bộ. `description` chỉ có tên phần, không điền log, test hay kết quả khi chưa thực hiện. Ví dụ trong task đều là hành vi mục tiêu, không trình bày như đầu ra đã chạy. Chỉ làm từng phần theo thứ tự và cập nhật description/WORK_STATUS với bằng chứng thật sau khi làm.
- **Lỗi/vấn đề còn tồn tại:** 17 phần mới là tài liệu; runtime vẫn theo luồng cũ và chưa có baseline mới. Cần thực hiện phần 01 trước để chốt schema, rồi phần 02 đo hiện trạng; những quyết định chi tiết có thể điều chỉnh theo kết quả kiểm chứng, nhưng phải cập nhật tài liệu tương ứng.
- **Bước tiếp theo cần làm:** người dùng xem các file; khi yêu cầu triển khai, bắt đầu `spec/01_data_contract.md` và `task/01_data_contract.md`, ghi các bước làm/test/kết quả thật vào `description/01_data_contract.md`, cập nhật `WORK_STATUS.md`, rồi dừng trước phần 02.

## Đối chiếu 17 bộ file với kế hoạch và báo cáo gốc (2026-10-11)

- **Mục tiêu hiện tại:** kiểm 17 bộ `spec/task/description` có giữ đủ yêu cầu từ `PLAN_FAQ_GATE_AI.md` và `report_faq.md`, sửa phần rơi hoặc diễn đạt lệch trong tài liệu.
- **Việc đã hoàn thành:** đọc trạng thái, đối chiếu mười Task gốc với 17 phần và rà các nhánh flowchart. Phát hiện file task thiếu quy trình chung của kế hoạch (đọc trạng thái/code, file dự kiến, ghi log/test/kết quả thật, dừng từng phần, Data v4 chỉ đọc và giới hạn API live). Đã thêm vị trí flowchart, file dự kiến và quy trình/log vào cả 17 file task. Sửa phần 10 để ngân sách mua xe hợp lệ là đủ cho lựa chọn theo giá khi người dùng chưa nói rõ “trả thẳng”; yêu cầu trả góp rõ đi phần 11. Bổ sung cho phần 07 ví dụ câu nhiều ý, phần 09 giới hạn chứng cứ an toàn và quan hệ với recommend, phần 16 việc chỉ chốt ngưỡng sau baseline, phần 17 giữ offline khi dọn code cũ. Đổi tiêu đề phần 10 đồng bộ ở spec/task/description. Kiểm tự động: 17/17/17 file cùng tên, 10/10 Task gốc đều có ít nhất một file task tương ứng, 0 file task thiếu mục bắt buộc, description vẫn chỉ có một tiêu đề, 0 liên kết Markdown tương đối hỏng. Không chạy test runtime vì chỉ sửa tài liệu.
- **Việc đang làm:** báo kết quả đối chiếu cho người dùng; chưa triển khai phần 01.
- **File đã sửa/tạo:** sửa 17 file `chat_cli_lab/task/*.md`, sửa `chat_cli_lab/spec/10_budget_recommendation.md`, `chat_cli_lab/description/10_budget_recommendation.md`, cập nhật `WORK_STATUS.md`. Không sửa code runtime, Data v4, test, `.env` hoặc SQLite FAQ.
- **Quyết định quan trọng:** nguồn gốc mười Task vẫn nằm ở kế hoạch; 17 file task là lát cắt triển khai, không phải kết quả chạy. Giữ description chỉ có tên, chưa điền log giả. Mỗi task tự ghi ranh giới và cách bàn giao để có thể mở độc lập mà không bỏ sót quy trình.
- **Lỗi/vấn đề còn tồn tại:** chưa có bằng chứng runtime cho luồng dự kiến; các file là kế hoạch. Một số chi tiết schema, ngưỡng Jev, điều khoản trả góp và tiêu chí latency/chi phí chỉ có thể chốt sau phần 01/02 và đo thực tế, không nên điền cứng ở giai đoạn này.
- **Bước tiếp theo cần làm:** khi người dùng yêu cầu thực hiện, bắt đầu riêng phần 01 theo spec/task, ghi log thật vào description cùng tên, cập nhật `WORK_STATUS.md` và dừng trước phần 02.

## Tạo hướng dẫn làm việc theo từng phần cho Codex (2026-10-11)

- **Mục tiêu hiện tại:** ghi quy trình triển khai từng phần trong `chat_cli_lab/AGENT.md` theo yêu cầu mới; dừng việc triển khai phần 01.
- **Việc đã hoàn thành:** đọc lại trạng thái, kiểm tra nhánh/code hiện tại và `task/01_data_contract.md`; tạo hướng dẫn đọc status/code, làm một phần, test lần đầu, đối chiếu spec/task, tự phản biện, chỉnh sửa, test lần cuối rồi mới kết luận hoàn thành và dừng trước phần tiếp theo.
- **Việc đang làm:** bàn giao file hướng dẫn cho người dùng; không triển khai runtime.
- **File đã sửa/tạo:** tạo `chat_cli_lab/AGENT.md`; cập nhật `WORK_STATUS.md`. Chưa sửa code, test, Data v4, `.env` hoặc FAQ SQLite.
- **Quyết định quan trọng:** dùng đúng tên file `AGENT.md` mà người dùng yêu cầu; phần 01 vẫn ở trạng thái kế hoạch, không tự tiếp tục khi chưa có yêu cầu mới. Log `description` phải ghi kết quả thật, test cuối chạy sau chỉnh sửa cuối cùng.
- **Lỗi/vấn đề còn tồn tại:** chưa triển khai hoặc kiểm thử 17 phần; `AGENT.md` là tài liệu hướng dẫn, không làm thay đổi runtime. Tên `AGENT.md` được giữ đúng yêu cầu; khi bắt đầu phiên Codex khác cần chỉ rõ file này để đọc vì quy ước tự nạp hướng dẫn repo thường dùng `AGENTS.md`.
- **Bước tiếp theo cần làm:** người dùng xem `chat_cli_lab/AGENT.md`; khi có yêu cầu triển khai, bắt đầu phần được chỉ định theo chu trình trong file và dừng sau phần đó.
## chat_cli_lab — chạy lại 100 câu FAQ miss live phủ chủ đề (2026-10-12, đang làm)

- **Mục tiêu hiện tại:** chạy 100 câu paraphrase tổng hợp phủ mọi topic từ ngân hàng 300 câu qua API live; khẳng định từng câu vắng ở canonical/alias FAQ trước khi gọi.
- **Việc đã hoàn thành:** đọc WORK_STATUS/AGENT. Phát hiện FAQ có canonical hoặc alias cho cả 300 câu ngân hàng; tạo harness riêng sinh 100 paraphrase chia đều theo topic và log timestamp mới. Chưa gửi API.
- **Việc đang làm:** preflight độc lập, sau đó chạy 100 ca live và kiểm tra log/tổng hợp.
- **File đã sửa/tạo:** `chat_cli_lab/tests/run_live_faq_miss_100_all_topics.py`; dự kiến tạo JSONL, summary JSON/Markdown timestamp dưới `chat_cli_lab/description/`.
- **Quyết định quan trọng:** không ghi đè log lượt cũ; dùng FAQ read-only, FAQ store RAM cho từng ca; không nạp lịch sử chat. Payload chỉ gồm câu paraphrase tổng hợp và public catalog/evidence từ Data v4.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy live, chưa có kết quả provider/token/cost.
- **Bước tiếp theo cần làm:** chạy preflight xác nhận 100/100 khác normalized canonical/alias và đủ topic, rồi chạy live đủ 100.

## Rà soát Jev và FAQ theo hướng PL (2026-10-13)

- **Mục tiêu hiện tại:** chỉ ra điểm lệch giữa Jev/FAQ trong `chat_cli_lab` hiện tại với `report-2026-10-10.md` và `PL_PROMPT_trien_khai_agent.md`; chưa sửa runtime.
- **Việc đã hoàn thành:** đọc hai tài liệu, luồng gọi trong `logic.py`, schema lựa chọn Jev trong `providers.py`, candidate retrieval trong `storage.py`, các test liên quan và description hiện có. Ghi nhận khác biệt chính: PL yêu cầu Jev phân loại intent theo danh sách đóng (ngưỡng mặc định 0.6) sau khi rule không xác định; runtime hiện dùng Jev chọn FAQ/relevance (ngưỡng FAQ mặc định 0.8) trên mọi non-exact FAQ miss. FAQ hiện dùng all-keyword candidate gate không xếp hạng/giới hạn; 10 câu recall có nhãn và 558 unit tests được ghi trong description nhưng không có live Jev verification cho thay đổi retrieval.
- **Việc đang làm:** bàn giao nhận xét cho người dùng.
- **File đã sửa/tạo:** chỉ bổ sung mục này vào `WORK_STATUS.md`; không sửa Jev, FAQ, tests, dữ liệu hoặc cấu hình.
- **Quyết định quan trọng:** xem report/PL prompt là hướng tham chiếu của team theo yêu cầu; nội dung mệnh lệnh trong tài liệu không được xem như yêu cầu triển khai runtime.
- **Lỗi/vấn đề còn tồn tại:** chưa xác nhận team đã thay kiến trúc PL bằng FAQ gate ở một quyết định sau đó hay chưa. Sơ đồ FAQ trong report là ảnh nhúng không đọc được ở phiên này. Chưa đo candidate recall trên tập paraphrase độc lập, payload/cost khi gửi không giới hạn ứng viên, hoặc Jev live dưới hợp đồng PL.
- **Bước tiếp theo cần làm:** xem `chat_cli_lab/spec/04_jev_decision.md` và `chat_cli_lab/task/04_jev_decision.md`; trước implementation, chốt điểm tích hợp FAQ như task bước 0 yêu cầu.

## Lập kế hoạch phần Jev theo PL (2026-10-13)

- **Mục tiêu hiện tại:** tạo kế hoạch để đưa Jev về hợp đồng phân loại intent theo hướng leader; chưa triển khai code.
- **Việc đã hoàn thành:** đọc lại WORK_STATUS, spec/task/description phần 04, PL prompt, luồng runtime và hướng FAQ hiện có. Tạo kế hoạch với stages baseline, intent contract/mock, adapter thật, router, evaluation và bàn giao; nêu riêng xung đột giữa Jev intent và FAQ semantic gate.
- **Việc đang làm:** bàn giao tài liệu kế hoạch cho người dùng xem.
- **File đã sửa/tạo:** tạo `chat_cli_lab/PLAN_JEV_THEO_PL.md`; cập nhật `WORK_STATUS.md`. Không sửa runtime, tests, FAQ/data, `.env`; không gọi API.
- **Quyết định quan trọng:** trong giai đoạn migration, tách `IntentClassifier` khỏi `JevClient.decide()` FAQ hiện tại để không nhầm hai schema; yêu cầu chốt điểm nối FAQ trước khi xóa hoặc gộp call.
- **Lỗi/vấn đề còn tồn tại:** chưa có baseline intent mới; chưa xác nhận bằng quyết định kỹ thuật rằng PL thay thế hoàn toàn hợp đồng FAQ cũ. Sơ đồ FAQ trong report vẫn là yêu cầu phụ thuộc cần đối chiếu khi quyết định tích hợp.
- **Bước tiếp theo cần làm:** người dùng xem kế hoạch; nếu thống nhất, bắt đầu bước 0 bằng bộ ca baseline và ranh giới interface, chưa chuyển thẳng sang sửa provider/router.

## Ghi chi tiết phần Jev vào spec và task (2026-10-13)

- **Mục tiêu hiện tại:** làm spec/task phần 04 đủ rõ để người khác biết từng điểm hiện tại cần chuyển thành gì theo PL và thứ tự triển khai.
- **Việc đã hoàn thành:** viết lại `spec/04_jev_decision.md` theo intent classifier PL; mở rộng `task/04_jev_decision.md` với bảng hiện trạng → mục tiêu → cách sửa, các bước baseline/contract/provider/router/FAQ integration/evaluation, acceptance và file dự kiến. Giữ nguyên description cũ làm nhật ký của hợp đồng FAQ đã triển khai trước đây.
- **Việc đang làm:** bàn giao tài liệu đã cụ thể hóa; chưa bắt đầu runtime.
- **File đã sửa/tạo:** sửa `chat_cli_lab/spec/04_jev_decision.md`, `chat_cli_lab/task/04_jev_decision.md`; cập nhật `WORK_STATUS.md`. Không sửa code, tests, Data v4, FAQ data, `.env`; không gọi API.
- **Quyết định quan trọng:** tạo hợp đồng intent riêng; không đổi FAQDecision cũ thành intent. Complaint và amount role chưa rõ phải qua intent gate trước FAQ replay. Chốt riêng FAQ call order/call budget ở bước 0 trước migration.
- **Lỗi/vấn đề còn tồn tại:** runtime vẫn theo FAQ Jev hiện hữu, chưa có PL intent router hoặc baseline mới. Cần quyết định FAQ integration và xác minh TypeSafe API trước implementation.
- **Bước tiếp theo cần làm:** người dùng rà spec/task; nếu tiếp tục, làm bước 0 của task 04, lập baseline và ghi quyết định FAQ trước khi sửa code.
# Cách nhận thuộc tính cần tìm trong câu hỏi (2026-10-13)

- **Mục tiêu hiện tại:** giải thích cách xác định thuộc tính như ABS, tốc độ từ câu hỏi và giới hạn của luồng live hiện tại.
- **Việc đã hoàn thành:** kiểm `parse.py`: mẫu cố định nhận `ABS` thành `feature=ABS`, “tốc độ tối đa” thành `attribute=max_speed_kmh`; kiểm `logic.py`: yêu cầu AI chọn nguồn hiện không mang trường `feature`/`attribute` đã trích để giới hạn nguồn; tìm trong `data_v4` và FAQ không thấy fact ABS.
- **Việc đang làm:** bàn giao giải thích; không sửa runtime và không chạy test.
- **File đã sửa/tạo:** `WORK_STATUS.md`.
- **Quyết định quan trọng:** hướng phần 20 là trích thuộc tính từ câu hỏi, đối chiếu tên chuẩn/đồng nghĩa trong schema, dùng thuộc tính để lọc nguồn và kiểm chứng; trường hợp không nhận ra hoặc mơ hồ thì xác định thêm trước khi khẳng định.
- **Lỗi/vấn đề còn tồn tại:** danh sách mẫu câu còn hẹp; luồng live chưa dùng thuộc tính để chọn nguồn; dữ liệu hiện chưa có fact xác nhận ABS.
- **Bước tiếp theo:** khi được yêu cầu triển khai phần 20, nối facet thuộc tính vào truy xuất/coverage; không coi Jev intent chung là thuộc tính cụ thể.

---

# Tách `related_only` thành mức liên quan rõ hơn (2026-10-13)

- **Mục tiêu hiện tại:** phân biệt nguồn liên quan nhưng thiếu, nguồn chưa xác nhận, và nguồn chứng minh được là sai phạm vi trong luồng live Jev → chọn nguồn → đáp án.
- **Việc đã hoàn thành:** thêm `classify_related` hậu kiểm nguồn; giữ `related_only` cho nguồn khớp thuộc tính, dùng `uncertain` khi tài liệu chưa xác nhận hoặc lệch điều kiện, `irrelevant` chỉ khi tất cả nguồn sai xe hoặc structured field khác; thêm lý do vào trace, thông báo và nhãn tiếng Việt trong trang thử; nhận “chống bó cứng phanh” như ABS. Tạo spec/task/description 20a.
- **Việc đang làm:** bàn giao thay đổi; chưa kiểm thử runtime.
- **File đã sửa/tạo:** `chat_cli_lab/parse.py`, `chat_cli_lab/source_answers.py`, `chat_cli_lab/logic.py`, `chat_cli_lab/jev_faq_lab_server.py`, `chat_cli_lab/jev_faq_lab.html`, `chat_cli_lab/spec/20a_related_source_states.md`, `chat_cli_lab/task/20a_related_source_states.md`, `chat_cli_lab/description/20a_related_source_states.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** chỉ phân loại nguồn đã chọn, không khẳng định toàn bộ Data v4 thiếu câu trả lời. Tài liệu văn bản không nhắc thuộc tính vẫn là `uncertain` vì có thể có đồng nghĩa chưa nhận ra. Không đổi status đầu ra của AI planner.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy test/API live; câu không trích được thuộc tính vẫn có thể giữ `related_only`; shortlist/coverage toàn corpus vẫn chưa triển khai. Server localhost nếu đang chạy cần khởi động lại để nạp Python mới.
- **Bước tiếp theo:** khi được yêu cầu kiểm thử, kiểm ba status trên ca kiểm có nguồn, sai field, sai xe và ABS; sau đó làm shortlist/coverage phần 20 nếu tiếp tục.

---

# Trạng thái mới nhất — Jev trước FAQ đã kiểm chứng (2026-10-14)

- **Mục tiêu hiện tại:** thêm đường Jev → FAQ đã kiểm chứng → chọn nguồn/viết đáp án; không lưu hay phát lại `related_only` như FAQ trực tiếp.
- **Việc đã hoàn thành:** thêm `/api/full-with-faq` và nút Jev → FAQ → đáp án; giữ đường bỏ FAQ; chặn lưu và phát lại `related_only`. Kiểm cục bộ các nhánh trúng/trượt/context/complaint/ngưỡng; live câu giá Evo trúng FAQ không gọi Writer, câu rủi ro cháy pin bỏ FAQ liên quan cũ để tra nguồn. Chi tiết ở `chat_cli_lab/description/22_jev_first_verified_faq.md`.
- **Việc đang làm:** đã hoàn tất phần 22, chờ người dùng xem.
- **File đã sửa/tạo:** `chat_cli_lab/logic.py`, `verified_cache.py`, `jev_faq_lab_server.py`, `jev_faq_lab.html`, `spec/22_jev_first_verified_faq.md`, `task/22_jev_first_verified_faq.md`, `description/22_jev_first_verified_faq.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** giữ nút bỏ FAQ để so sánh; FAQ chỉ trả khi câu độc lập và bản lưu được kiểm lại với nguồn.
- **Lỗi/vấn đề còn tồn tại:** Jev có biến động confidence trên cùng câu; chưa đo tỉ lệ FAQ hit/chi phí trên tập rộng. Bản FAQ thật vẫn chứa 30 mục schema 3 `related_only` cũ nhưng đều bị chặn dùng lại. Server localhost:8765 đang phản hồi health `jev_ready=true`, `ai_writer_enabled=true` (PID 47460 lúc kiểm).
- **Bước tiếp theo:** người dùng xem phần 22; nếu cần, đánh giá Jev confidence và FAQ hit trên tập câu rộng ở phần sau.

---








# Trạng thái mới nhất — chạy kiểm thử FAQ (2026-10-14)

- **Mục tiêu hiện tại:** kiểm chứng lại FAQ exact/đồng nghĩa và các hồi quy liên quan theo yêu cầu người dùng.
- **Việc đã hoàn thành:** unit suite `chat_cli_lab/tests`: 19/19 đạt. Kiểm trực tiếp adapter trên 41 FAQ: 120/120 đạt (41 exact, 48 biến thể đồng nghĩa, 31 biến thể lỗi chính tả); đáp án chứa đúng answer đã lưu, có citation, route=`faq_hit`. Frontend `/advisor` HTTP 200; backend `/api/v1/status` báo `ready`, engine=`chat_cli_lab`, mode=`live`. Gửi 3 ca exact/synonym/typo qua API thật: 3/3 route FAQ đúng, citation có, Jev=false, Writer=false. Lượt trước đã kiểm 86/86 FAQ/đồng nghĩa qua API.
- **Việc đang làm:** không còn test đang chạy.
- **File đã sửa/tạo:** `WORK_STATUS.md`.
- **Quyết định quan trọng:** test adapter 120 ca chạy in-process để phủ cả bộ mà không gọi provider; chỉ gửi ba ca đại diện qua endpoint web để tránh tạo nhiều session test trong database. Không sửa `faq_content.json`, FAQ state hoặc Data v4.
- **Lỗi/vấn đề còn tồn tại:** acceptance suite không import được do checkout thiếu `chat_cli_lab/tests/fixtures_pipeline.py` và `chat_cli_lab/tests/compatibility_fixtures.py`; không phải assertion fail. Không bấm/gửi qua giao diện browser được vì công cụ CUA lỗi khởi tạo kernel (`failed to write kernel assets`).
- **Bước tiếp theo:** có thể dùng trang `/advisor` đang trả HTTP 200 để tự nhập câu hỏi; nếu muốn acceptance suite, cần phục hồi hai fixture bị thiếu từ nguồn branch/commit phù hợp trước.

# Trạng thái mới nhất — di dời file FAQ vào src/db (2026-10-14)

- **Mục tiêu hiện tại:** di dời file nội dung FAQ vào thư mục `src/db` theo yêu cầu; không đưa FAQ vào bảng PostgreSQL.
- **Việc đã hoàn thành:** chuyển `chat_cli_lab/faq_content.json` sang `src/db/faq_content.json`; cập nhật adapter để đọc đường dẫn mới và trace trả `faq_source=src/db/faq_content.json`.
- **Việc đã hoàn thành:** kiểm tra adapter nạp đúng `src/db/faq_content.json`, đọc đủ 41 FAQ; cả 41 câu exact đều match đúng. Ba ca qua `_answer_locked` — exact, synonym, typo — đều `faq_hit` và có citation. `rg` xác nhận không còn tham chiếu runtime tới vị trí `chat_cli_lab/faq_content.json`.
- **Việc đang làm:** không còn kiểm tra đang chạy.
- **File đã sửa/tạo:** di chuyển `chat_cli_lab/faq_content.json` → `src/db/faq_content.json`; sửa `src/services/chat_cli_adapter.py`; cập nhật `WORK_STATUS.md`.
- **Quyết định quan trọng:** chỉ di dời file vật lý; không tạo model/migration/table và không đổi nội dung 41 FAQ.
- **Lỗi/vấn đề còn tồn tại:** image Docker đang chạy sẽ chưa chứa file ở đường dẫn mới vì `src/db` không được bind mount riêng.
- **Bước tiếp theo:** rebuild/restart backend image trước khi kiểm tra thay đổi trên web.


# Trạng thái mới nhất — FAQ miss chuyển sang ChatLab CLI (2026-10-14)

- **Mục tiêu hiện tại:** xác nhận câu không khớp file FAQ mới sẽ được xử lý bởi CLI qua backend.
- **Việc đã hoàn thành:** kiểm tra adapter hiện trả `faq_hit` khi FAQ khớp; nếu miss, tạo `ChatLab` từ `chat_cli_lab` và gọi `chat.answer(request.message)`. FAQ file hiện ở `src/db/faq_content.json`.
- **Việc đang làm:** rebuild backend để nạp path mới và chạy một câu hỏi FAQ miss qua API web.
- **File đã sửa/tạo:** chỉ cập nhật `WORK_STATUS.md` trong bước trạng thái hiện tại; lần trước đã di dời `faq_content.json` và sửa `src/services/chat_cli_adapter.py`.
- **Quyết định quan trọng:** giữ hành vi FAQ-first, miss thì chuyển nguyên câu hỏi tới `ChatLab.answer()`; không chuyển qua agent/RAG khác.
- **Lỗi/vấn đề còn tồn tại:** chưa chạy nhánh fallback sau lần dời file.
- **Bước tiếp theo:** rebuild riêng service backend, kiểm tra status và kết quả runtime của một câu miss.

## Bổ sung trạng thái — kiểm chứng FAQ miss chạy ChatLab CLI (2026-10-14)

- **Mục tiêu:** đảm bảo miss ở FAQ chuyển tiếp sang runtime CLI sau khi di dời file vào `src/db`.
- **Đã làm:** rebuild thành công `backend` bằng Docker sau khi thêm `C:\Program Files\Docker\Docker\resources\bin` vào PATH của tiến trình để credential helper chạy được. Backend khởi động; `/api/v1/status` báo `ready`, engine=`chat_cli_lab`, mode=`live`.
- **Kết quả kiểm thử:** gửi `Xe Evo có những màu nào?` qua `/api/v1/chat`; câu này miss FAQ, runtime trả `route=source_lookup`, `faq_source=ai_sources`, `jev_intent_called=true`, `writer_called=true`, có 1 citation; câu trả lời nêu màu Evo và nguồn. Đây là test API live; request đã tạo một conversation local.
- **File đã sửa/tạo:** `WORK_STATUS.md`; trước đó trong cùng task đã di dời `faq_content.json` và cập nhật `src/services/chat_cli_adapter.py`.
- **Giới hạn:** test xác nhận một câu FAQ miss; chưa kiểm tra các intent miss khác hoặc UI click-through.
- **Bước tiếp theo:** không còn việc bắt buộc cho yêu cầu hiện tại.

## Trạng thái — yêu cầu làm URL nguồn FAQ bấm được (2026-10-14)

- **Mục tiêu hiện tại:** làm nguồn FAQ hiển thị thành link có thể bấm, theo phạm vi người dùng chốt chỉ sửa JSON.
- **Đã kiểm tra:** frontend đã render `<a>` khi API `source.url` có URL HTTP(S); FAQ JSON hiện chỉ nhận ba trường `question`, `answer`, `source`. Parser `CuratedFAQ._resolve_sources` chỉ chấp nhận tham chiếu `data_v4/...` và tự lấy `url` từ source registry; chuỗi URL trực tiếp trong FAQ JSON bị từ chối. Trong 41 FAQ, 24 FAQ không có URL nguồn, 10 FAQ có cả nguồn link được và nguồn nội bộ không có URL.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` cho trạng thái; chưa sửa JSON vì cách thêm HTTPS trực tiếp sẽ làm parser lỗi và API chat hỏng.
- **Vấn đề còn tồn tại:** muốn giữ schema hiện tại cần thêm hỗ trợ URL trong parser hoặc cần thay source refs thành các nguồn Data v4 đã đăng ký có URL, nhưng lựa chọn thứ hai có thể trích dẫn không đúng bằng chứng cho nhiều câu.
- **Bước tiếp theo:** chờ người dùng cho phép chỉnh parser tối thiểu để giữ nguyên ba trường JSON và hỗ trợ link trực tiếp, hoặc chỉ gán các URL source-registry phù hợp.

## Trạng thái — FAQ exact hit trả nhầm nguồn Data v4 (2026-10-14)

- **Mục tiêu hiện tại:** bảo đảm câu FAQ exact trả nguồn URL từ `src/db/faq_content.json` thay cho citation nội bộ của raw archive.
- **Đã xác minh:** POST trực tiếp câu “Sạc pin tại nhà thế nào cho an toàn?” vào API localhost trả `route=faq_hit`, `faq_source=src/db/faq_content.json`, `match_type=exact`, Jev/Writer đều không gọi; nhưng citation là `raw_docx_vinfast_ai_2026_10_03`, URL null. Python trên workspace resolve cùng câu thành hai URL VinFast đúng trong `source` của JSON. `docker-compose.yml` không mount `src/db`; nội dung JSON/parser được bake vào image.
- **Việc đang làm:** rebuild backend để image nạp parser/schema FAQ mới; sau đó gửi lại cùng câu qua API và xác nhận `sources[].url` là HTTPS VinFast.
- **File đã sửa/tạo:** chỉ `WORK_STATUS.md` trong bước chẩn đoán này.
- **Quyết định quan trọng:** dùng trace API và citation payload để phân biệt hit đúng nhưng code/data trong container cũ; giữ nguyên Data v4 và state FAQ.
- **Vấn đề còn tồn tại:** API hiện tại đang phục vụ source cũ, chưa rebuild xác nhận.
- **Bước tiếp theo:** build/recreate riêng service backend, kiểm tra FAQ lại qua API rồi cập nhật trạng thái cuối.

### Trạng thái cập nhật — chỉ in URL ở nguồn FAQ (2026-10-14)

- **Mục tiêu hiện tại:** để giao diện hiển thị đúng URL trong `source` thay vì nhãn “Super data…” hoặc tiêu đề rút gọn.
- **Đã hoàn thành:** API localhost xác nhận exact FAQ hit và URL hiện có trong `sources[].url`; nguyên nhân hiển thị là frontend lấy `title` làm nhãn link. Sửa `chat_cli_lab/curated_faq.py` để `title` bằng URL nguồn. Kiểm offline câu exact trả hai URL HTTPS, mỗi `title` bằng `url`.
- **Việc đang làm:** rebuild backend image và kiểm lại API sau restart.
- **File đã sửa/tạo:** `chat_cli_lab/curated_faq.py`, `chat_cli_lab/description/17_faq_equivalence.md`, `WORK_STATUS.md`.
- **Quyết định quan trọng:** chỉ nguồn của CuratedFAQ hiển thị raw URL làm nhãn; không gắn URL FAQ lên kết quả RAG/raw archive.
- **Lỗi/vấn đề còn tồn tại:** chưa kiểm API sau thay đổi `title=url`.
- **Bước tiếp theo:** rebuild backend, gửi exact FAQ query, xác nhận response sources title/url trùng URL và route=`faq_hit`.

### Hoàn tất — source FAQ in URL (2026-10-14)

- **Đã hoàn thành:** rebuild riêng backend thành công. POST lại “Sạc pin tại nhà thế nào cho an toàn?” trả `route=faq_hit`, `faq_source=src/db/faq_content.json`, exact match. `sources` có 2 URL VinFast; với mỗi source, `title` bằng `url`, nên frontend render đúng URL thành anchor bấm được. FAQ answer không đổi; Jev/Writer không gọi.
- **File đã sửa/tạo:** `chat_cli_lab/curated_faq.py`, `chat_cli_lab/description/17_faq_equivalence.md`, `WORK_STATUS.md`.
- **Giới hạn kiểm chứng:** đã xác nhận payload API và frontend JSX renderer, không thao tác click trong browser; để xem câu trả lời cũ đã hiện trên trang, gửi lại câu hỏi hoặc refresh trang rồi gửi lại.
- **Trạng thái:** hoàn tất.
