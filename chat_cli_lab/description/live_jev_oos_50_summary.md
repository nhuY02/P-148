# Live Jev-only — 50 câu ngoài phạm vi

- Hoàn tất: 50/50 Jev live; router từ chối 35/50; Vilao calls: 0.
- Jev chọn `unrelated`: 50/50; confidence min/mean/max: 0.86/0.98/1.00.
- Lý do router: `{"clear_unrelated": 35, "domain_signal_conflicts_with_unrelated": 15}`.
- Usage: 139,926 input tokens; 4,728 output tokens; cost Jev báo USD 0.00587689.
- 15 câu đi tiếp đều có confidence Jev cao nhưng bị router giữ lại bởi lexical domain guard; các từ trùng nằm trong `ai_branch_examples` ở JSON summary.
- Mô phỏng tăng ngưỡng trên cùng confidence (offline, không gọi lại API): 0.8: 35/50 bị từ chối, 0.85: 35/50 bị từ chối, 0.9: 33/50 bị từ chối, 0.95: 31/50 bị từ chối, 0.98: 26/50 bị từ chối, 0.99: 23/50 bị từ chối.
- Lần thử sandbox đầu thất bại DNS trước phản hồi HTTP; sau đó chạy lại thành công bằng network execution đã được duyệt. Không gọi Vilao, không sửa FAQ bền vững, không lưu raw responses/keys.
- Giới hạn: bộ này chỉ chứa câu ngoài phạm vi tổng hợp, chưa có câu xe/xã giao đối chứng nên không đủ để chốt ngưỡng tối ưu.
- JSONL từng câu: `description/live_jev_oos_50.jsonl`; summary: `description/live_jev_oos_50.summary.json`.
