"""Expose factual context without treating failed calculations as successful."""


def factual_payload(invocation):
    result = invocation["result"]
    if invocation.get("tool_name") == "compare_with_gasoline":
        return (result.get("data") or {}).get("verified_context")
    if invocation.get("tool_name") == "create_finance_request" and result["status"] == "needs_confirmation":
        return result.get("verified_context")
    if result["status"] in {"success", "ok", "estimate"}:
        return result.get("data")
    if (invocation.get("tool_name") == "estimate_installment"
            and result["status"] == "not_configured"):
        payload = result.get("data") or {}
        context = payload.get("verified_context")
        if (isinstance(context, dict) and context.get("status") in {"success", "ok"}
                and context.get("vehicle") and context.get("source")):
            return context
    return None
