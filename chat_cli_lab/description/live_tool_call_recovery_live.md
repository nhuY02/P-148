# Live retest — 8 ca gọi tool còn sót

- Hoàn tất: 8/8; Jev 8 calls; Vilao 21 calls.
- Route: `{"tool_answer": 6, "related_only": 1, "none": 1}`.
- Tool requests/results: 6/6.
- Tool names/status: `{"names": {"calculate_operating_cost": 6}, "statuses": {"needs_info": 6}}`.
- API methods: `{"decide": 8, "plan_sources": 8, "compose_grounded": 8, "verify_rewrite": 5}`.
- Câu hỏi tổng hợp từng vắng khỏi FAQ canonical/alias; FAQ bền vững không đổi và không nạp session history.
- JSONL từng ca: `live_tool_call_recovery_live.jsonl`; summary JSON: `live_tool_call_recovery_live.summary.json`.
