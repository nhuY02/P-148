"""Quota responses and explicit handoff actions do not require a model."""
import json
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from .finance import action_reply, finance_actions

HANDOFF_PROMPT = "Tôi muốn nhân viên hỗ trợ tiếp"


async def handle_limit(old, message, cfg, executor, info, started):
    pending = old.native_memory.get("pending_action")
    requested = message.strip().casefold().rstrip(".! ") == HANDOFF_PROMPT.casefold()
    result = None
    if pending and executor.confirmed:
        name, args = pending.get("tool_name"), pending.get("arguments")
        spec = executor.registry.get(name)
        if spec and spec.writes and isinstance(args, dict):
            result = await executor.execute({"id": "quota-confirmation", "function": {
                "name": name, "arguments": json.dumps(args)}}, remaining=cfg.agent_tool_timeout)
    elif pending and executor.cancelled:
        result = {"status": "cancelled"}
    elif requested and not pending:
        question = old.native_memory.get("quota_pending_question") or "Khách cần nhân viên tư vấn tiếp."
        result = await executor.execute({"id": "quota-handoff", "function": {
            "name": "handoff_to_human", "arguments": json.dumps({"summary": question[:1000]})}},
            remaining=cfg.agent_tool_timeout)
    finance_reply = action_reply(executor)
    if finance_reply:
        reply = finance_reply
    elif result and result["status"] == "success":
        reply = "Đã ghi nhận yêu cầu để nhân viên hỗ trợ tiếp."
    elif result and result["status"] == "needs_confirmation":
        reply = "Bạn xác nhận chuyển nội dung sau đến nhân viên hỗ trợ nhé: “" + executor.pending["arguments"]["summary"] + "”? Trả lời “xác nhận” hoặc “hủy”."
    elif result and result["status"] == "cancelled":
        reply = "Đã hủy yêu cầu chuyển nhân viên. Hội thoại vẫn được giữ nguyên."
    else:
        if info.get("reason") == "concurrent_requests":
            reply = "Hệ thống đang xử lý các lượt tư vấn khác. Bạn vui lòng thử lại sau vài giây; hội thoại vẫn được giữ. "
        elif info.get("resets_at"):
            reset = datetime.fromisoformat(info["resets_at"]).astimezone(ZoneInfo("Asia/Saigon"))
            when = f"{reset:%H:%M} ngày {reset:%d/%m/%Y} (giờ Việt Nam)"
            reply = f"Hạn mức tư vấn AI hiện tại đã hết. Bạn có thể tiếp tục ngay trong cuộc trò chuyện này từ {when}, không cần xóa hoặc reset phiên. "
        else:
            reply = "Tính năng tư vấn AI tạm thời chưa khả dụng. Hội thoại của bạn vẫn được giữ. "
        reply += "Bạn vẫn có thể xem các FAQ được hỗ trợ, hoặc nhắn “Tôi muốn nhân viên hỗ trợ tiếp” để yêu cầu hỗ trợ."
    new = old.model_copy(deep=True)
    new.runtime, new.state_version = "native", 2
    new.history = (old.history + [{"role": "user", "content": message}, {"role": "assistant", "content": reply}])[-cfg.max_history_turns * 2:]
    new.native_memory.update({"last_stop_reason": "quota_action" if result else "window_limit",
                              "pending_action": executor.pending, "finance_draft": executor.finance_draft,
                              "finance_contact": executor.finance_contact})
    new.native_memory["finance_mode"] = executor.finance_mode
    if not result:
        new.native_memory["quota_pending_question"] = message
    if executor.ticket:
        new.pending_handoff = executor.ticket["id"]
    from .compatibility import presentation
    _, _, sources = presentation(executor.invocations)
    return {
        "reply": reply, "intent": "unclear", "source": "quota", "path": "rule", "mask": 0,
        "needs_handoff": bool(new.pending_handoff), "ticket_id": new.pending_handoff,
        "used_tools": [i["tool_name"] for i in executor.invocations if i["result"]["status"] == "success"],
        "sources": sources, "recommendations": [], "cost_usd": 0, "input_tokens": 0, "output_tokens": 0,
        "model": "quota/control", "llm_calls": [], "model_calls": 0, "model_call_count": 0,
        "model_calls_total": new.total_model_calls, "tool_steps": len(executor.invocations), "retry_count": 0,
        "clarify": bool(executor.pending), "verifier_pass": True,
        "stop_reason": new.native_memory["last_stop_reason"], "quota": info,
        "suggested_actions": finance_actions(executor) or ([{"action_id": "quota-handoff", "label": "Nhờ nhân viên hỗ trợ", "prompt": HANDOFF_PROMPT,
                               "action_type": "send_message"}] if not result else []),
        "latency_ms": round((time.perf_counter() - started) * 1000, 2),
    }, new.model_dump()
