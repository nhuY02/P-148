# Sửa ba chỗ FAQ — lưu ngay, dùng lại, bất mãn mới sửa

## 2026-10-11 — Yêu cầu và đối chiếu

Người dùng yêu cầu sửa cả3chỗ FAQ đã phân tích, đồng thời xác nhận: người dùng im lặng vẫn lưu, bất mãn mới chạy AI làm lại và cập nhật. Đây là chính sách mới thay production một fact/commit sau sự kiện của17_ai_source_selection và schema2 lịch sử. Đã đọc WORK_STATUS, AGENT, spec/task14,15 và code hiện tại; xác định runtime WriterClient.plan_sources là đường cần sửa, không suy fixtures lịch sử là API mới đã được đo.

Điều kiện hoàn thành: nhiều chứng cứ có nguồn lưu được; cùng câu/điều kiện hỏi lại không gọi Vilao; reject ngừng dùng bản cũ trước rewrite và chỉ cập nhật sau kiểm; giữ JSON/nguồn/phép tính/TTL/private guard; không nâng legacy bằng đổi version. Không sửa Data v4/.env/SQLite thật; test RAM/temp/public synthetic, không API live; không branch/stash/commit/push.

## 1. Thay đổi và lý do

- Thêm verified_cache.py, schema3: key từ normalized request + typed scope + Data fingerprint. Lưu ngay sau writer validated và replay chứng cứ/tool đạt. `feedback_policy.event=verified_without_feedback,user_confirmed=false`; không đợi accept/topic change/close. Accept thật được AI xác định mới confirm metadata.
- Không giới hạn một fact: chấp nhận source_records nhiều phần/tài liệu có nguồn. Related-only giữ nguyên cảnh báo, không được đổi thành kết luận trực tiếp. Tool giá public gồm nearest/bounds/extrema và tool18 public có thể replay: lưu input/output/version/assumptions/source scope; source bytes, output và answer_parts phải khớp khi dùng lại. Thu nhập/PII/hồ sơ, budget cá nhân và tool phụ thuộc input phiên không vào FAQ chung.
- Gate FAQ chạy trước AI. Exact normalized question có code-equivalent/source scope đã kiểm được hit không cần Jev; cache khác vẫn tìm ứng viên qua Jev. Production không gọi assess_feedback riêng cho mọi lượt. Nếu miss, plan_sources bắt buộc JSON feedback cùng4khóa selection, phân tích phản hồi/ngữ cảnh và chọn dữ liệu trong cùng request. Câu mới thông thường source+writer=2Vilao; cache hợp lệ0. Tool review có thể thêm request.
- Reject có refers_to_answer → đánh dấu key trước là disputed trước writer, giữ câu gốc/feedback làm revision context; confidence thấp không ngăn việc tạm ngừng dùng đáp án bị chê. Bản sửa phải replay/validated rồi transaction cập nhật question/answer. Rewrite fail giữ disputed, không phục hồi old answer. Lưu answered_question để phản hồi tiếp vẫn nhắm câu gốc. Nếu phản hồi đổi yêu cầu/scope, không ghi đáp án khác scope đè FAQ gốc; câu mới rõ ràng được cache riêng.
- Cache schema3 kiểm request/scope/key/hash/expiry/fingerprint/replay, không phụ thuộc bộ nhận intent từ khóa schema2. Nguồn khác điều kiện pin/sạc/giá không được admission; ngân sách chung phải có numeric tool replay. Câu phụ thuộc phiên không dùng làm public key. Câu <=1000ký tự không bị cắt về350ở schema3.
- storage.candidates nhận v2/v3; source v3 có validator riêng; row_visibility/audit hiểu schema3. Legacy0/1 không tự nâng chuẩn. Schema2 deferred candidate và code QueryFrame còn cho fixtures/provider lịch sử, không là đường production WriterClient.
- JSON phiên chứa source_feedback/answered_question; CLI ghi rõ feedback dùng cùng lượt source selection, tránh đếm nhầm thành thêm1request. FAQ JSON và Markdown view vẫn xuất sau save/update/touch/dispute/confirm.

## 2. Test đầu và phản biện

1. Test source hiện có14/14đạt sau đổi assertion deferred thành immediate.
2. Bộ FAQreuse16ca đầu:1failure/1error. Failure do fixture CountWriter trả chung object với request rồi mutate, làm sai mô phỏng HTTP; sửa deepcopy để test tamper độc lập. Error do test đọc export.items nhưng schema thật là export.rows; sửa assertion. Sau sửa16/16đạt. Fullunit lúc đó378/378đạt.
3. Phản biện/cải thiện: accept không thay feedback_target bằng câu xác nhận; sau rewrite vẫn giữ answered_question gốc. Feedback thiếu trong production response phải bị bác, không silently coi là other. Request metadata phải khớp key/canonical/original để chống thay scope; tool lấy input từ lịch sử không cache công khai. Thêm test legacy/version, expire, new scope, original metadata tamper, question>350, actual WriterClient mocked HTTP.
4. Phản biện cuối: điều kiện2pin phải được truyền vào projection kiểm giá, không chỉ đọc giá mặc định; generic budget không có numeric replay không cache. Thêm2ca riêng, đều đạt. Đây là admission/check nguồn, không khôi phục gate câu chữ để chặn AI trả lời.
5. Kiểm thêm phản hồi phụ thuộc ngữ cảnh: “đáp án sai rồi” không được thành FAQ độc lập. AI xác định reject/refers_to_answer dù confidence thấp vẫn dispute trước rewrite; rewrite thất bại giữ trạng thái này. Hai ca bổ sung đạt trong lần kiểm cuối.

## 3. Test cuối thực chạy

Python bundled C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe, `-B`, PYTHONUTF8=1, TEMP/TMP=chat_cli_lab/tests. Dùng unittest.TextTestRunner verbosity2 và ghi stdout thực vào faq_reuse_checks/*.txt, thống kê từ TestResult vào summary.json. Targeted suite gồm test_source_answers + test_faq_reuse; full discover tests/test*.py và acceptance/test*.py. Kết quả cuối sau các sửa đổi: **41/41 riêng, 389/389 unit, 62/62 acceptance**, tất cả 0 failures/0 errors. Bằng chứng: summary.json, targeted_final.txt, tests_final.txt, acceptance_final.txt. Toàn bộ controlled/offline, không gọi API live.

Controlled lifecycle có4lượt: câu giá Amio S2 mới → lưu schema3; lặp ngay → FAQhit; bất mãn/rút gọn → dispute rồi rewrite/cập nhật; lặp lại → FAQhit bản sửa. Callcounts thực của fixture: **[2,0,2,0]**, không separate feedback. Artifact faq_reuse_checks/controlled_lifecycle.json. Đây là controlled, không gọi API thật.

## 4. Giới hạn và bàn giao

Không chứng minh model live mới nhận biết feedback/đúng nghĩa mọi câu. Source status/relevance và feedback là nhận định AI; code chứng minh nguồn/giá trị/replay/scope, không toàn bộ ý nghĩa. Hỏi lại exact normalized request/cùng điều kiện có thể0Vilao; paraphrase chưa có alias có thể cần AI rồi lưu riêng, không cam kết mọi câu tương đương đều cachehit. Tool có thể thêm review calls. Không lưu đáp án không có chứng cứ/PII/hồ sơ riêng hay scope thiếu khả năng replay. FAQ cũ thật10mục không tự sửa/nâng version, câu mới đã kiểm tạo bản hợp lệ mới khi CLI chạy. Không đổi test frozen hoặc label để ép pass.

File sửa/tạo: verified_cache.py; logic.py,providers.py,storage.py,faq_hit.py,legacy_faq.py,main.py,json_data.py; tests/test_source_answers.py,test_faq_reuse.py; README,AGENT,LOGIC_AND_JEV,PLAN_FAQ_GATE_AI,report_faq,spec/task14; log này,faq_reuse_checks; WORK_STATUS.md.

## Audit toàn lab 2026-10-12

Source scope kiểm độc lập khi save và khi hit, kể cả FAQ cũ có proof/hash hợp lệ nhưng chọn sai xe. Guard giá không chỉ định pin cho phép nhiều giá có nhãn. Test faq_reuse 34/34 và regression cache; FAQ thật chỉ đọc.

Đối chiếu từng phần, lệnh, log red/fix/retest, full cuối 549/549 và acceptance 62/62: [nhật ký audit](audit_logic_20261012.md). Kết quả fixture/offline và API thật được ghi riêng; giới hạn/phần live còn mở xem nhật ký tổng. Yêu cầu kiểm toàn bộ hiện tại thay giới hạn dừng sau một phần của phiên cũ.

Kiểm cuối sau hardening metadata dedup/rewrite_proof và sửa “tối đa” bị nhầm đại từ: 19 regression methods, 39 module 552/552, full v3 552/552 (31.946s), acceptance v3 62/62 (0.365s). Các số 16 regression/549 ở đoạn trước là lượt trước sửa thêm. Log cuối và trạng thái API thật nằm trong nhật ký tổng.
