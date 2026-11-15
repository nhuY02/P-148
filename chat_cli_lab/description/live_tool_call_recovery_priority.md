# Live retest — 2 ca gọi tool còn sót

- Hoàn tất: 2/2; Jev 2 calls; Vilao 5 calls.
- Route: `{"tool_answer": 1, "none": 1}`.
- Tool requests/results: 1/1.
- Tool names/status: `{"names": {"calculate_operating_cost": 1}, "statuses": {"needs_info": 1}}`.
- API methods: `{"decide": 2, "plan_sources": 2, "compose_grounded": 2, "verify_rewrite": 1}`.
- Câu hỏi tổng hợp từng vắng khỏi FAQ canonical/alias; FAQ bền vững không đổi và không nạp session history.
- JSONL từng ca: `live_tool_call_recovery_priority.jsonl`; summary JSON: `live_tool_call_recovery_priority.summary.json`.
