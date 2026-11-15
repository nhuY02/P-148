# Kiểm lại các phần01–16 và18 — 2026-10-11

## Mục tiêu và phạm vi

Chạy riêng từng file kiểm các phần hiện có rồi chạy chung/acceptance và đánh giá hội thoại offline. Phần17 chưa triển khai, không được coi là đã test. Không gọi API live; model responses controlled, tool18/Data thực.

## Test đầu và lỗi phát hiện

- 27file riêng đều đạt; toàn suite ban đầu315tests và62acceptance đạt.
- Runner evaluation16.offline() bị dừng tại fresh_cache: AssertionError("Unexpected planner call"). Fixture PlannedWriter chưa có assess_feedback theo lifecycle mới; lượt2 không commit ứng viên FAQ, phải gọi planner thêm nhưng chỉ cấp1frame.
- Sửa evaluation16.py: feedback controlled của các lượt prespecified là other/has_new_request=true, không phải xác nhận hài lòng. Runtime tự validate/commit topic_change. Gọi close_session thật trước đo số FAQ và ghi event commit trong kết quả.
- Không sửa checks/evaluation_cases16.json/baseline_cases để ép pass; không sửa luồng sản phẩm. Thêm test_evaluation16 kiểm runner chạy8ca, fresh_cache chỉ1plannercall/FAQhit và fresh_usb commit ở session_close.
- Nhóm sửa5/5test đạt; sau đó chạy lại các file và test chung sau code cuối.

## Kết quả cuối

| Nhóm | Số test | Kết quả |
| --- | ---: | --- |
| tests/test_config.py | 2 | Đạt |
| tests/test_contract.py | 8 | Đạt |
| tests/test_baseline.py | 5 | Đạt |
| tests/test_faq_candidates.py | 5 | Đạt |
| tests/test_jev_decision.py | 7 | Đạt |
| tests/test_faq_hit.py | 10 | Đạt |
| tests/test_routing.py | 8 | Đạt |
| tests/test_queryframe_planner.py | 15 | Đạt |
| tests/test_clarification_session.py | 14 | Đạt |
| tests/test_evidence_executor.py | 20 | Đạt |
| tests/test_budget_recommendation.py | 16 | Đạt |
| tests/test_installment_policy.py | 14 | Đạt |
| tests/test_grounded_writer.py | 11 | Đạt |
| tests/test_answer_validation.py | 14 | Đạt |
| tests/test_composition.py | 10 | Đạt |
| tests/test_faq_storage.py | 13 | Đạt |
| tests/test_storage_view.py | 1 | Đạt |
| tests/test_legacy_faq.py | 9 | Đạt |
| tests/test_context_data.py | 21 | Đạt |
| tests/test_evaluation16.py | 5 | Đạt |
| tests/test_evidence_relevance.py | 21 | Đạt |
| tests/test_feedback_faq.py | 24 | Đạt |
| tests/test_flow.py | 25 | Đạt |
| tests/test_session_turns.py | 6 | Đạt |
| tests/test_tool_answers.py | 32 | Đạt |
| acceptance/test_invariants.py | 25 | Đạt |
| acceptance/test_target_behavior.py | 37 | Đạt |

Tổng27file chạy riêng: 378 test executions (316unit +62acceptance); chạy chung lại316unit/62acceptance đều đạt,0failure/error. Không cộng hai lượt chạy thành số ca độc lập.

- Đánh giá8ca hội thoại có nhãn tự soạn:8/8 đạt.
- Holdout cố định phần02:4/4 đạt; không phải bộ độc lập do người khác cung cấp.
- Frozen baseline offline:14/15. Ca chưa đạt faq_same_condition kỳ vọng FAQhit; offline không có planner/writer verified nên không lưu FAQ, trả source_lookup. Đây là giới hạn cũ vẫn còn, không che thành15/15. Đường FAQ hiện hành với providers controlled đạt trong fresh_cache và tests FAQ.
- Fingerprint Data trước/sau không đổi; hash FAQ SQLite thật trước/sau lượt cuối không đổi.0APIcalls.

## Tự phản biện và giới hạn

Green unit tests chưa bảo đảm đánh giá hội thoại chạy được; đã bổ sung test gọi toàn runner để bắt lỗi fixture lifecycle này. Đóng phiên có ghi rõ lý do, không coi im lặng là hài lòng. Không thay runtime để lưu FAQ thiếu xác minh. Chưa đo API model thật/latency/cost18; không kiểm backend callers mặc định cần src.services còn vắng. Grammar tool input hữu hạn như log18.

## Lệnh và artifacts

Python: C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe; PYTHONUTF8=1, TEMP/TMP=chat_cli_lab/tests.
Runner dùng unittest.TestLoader.discover theo từng test_*.py rồi discover toàn tests/acceptance, TextTestRunner verbosity2. providers.post_json bị patch để chặn network; evaluation16.OUT đổi sang thư mục lượt này, không ghi đè artifacts16/18 cũ.

- [Groups JSON](groups.json) và [log riêng](groups.txt).
- [Unit JSON](tests.json) / [log chung](tests.txt).
- [Acceptance JSON](acceptance.json) / [log](acceptance.txt).
- [Đánh giá hội thoại](16_offline_evaluation.json).
- [Tổng kết máy đọc](summary.json).

## Bàn giao

Code chỉ sửa evaluation16.py và tests/test_evaluation16.py để đánh giá đúng lifecycle hiện tại. Ghi trạng thái/log hiện hành, không làm phần17. Hoàn tất lượt kiểm offline; dừng.
