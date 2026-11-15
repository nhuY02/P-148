"""Bounded native tool loop with a structured, grounded vehicle-fact workflow."""
import asyncio
from asyncio import sleep as retry_sleep
import json
import logging
import time
from uuid import uuid4
from pydantic import ValidationError

from app.config import get_settings
from .resilience import audit, classify_failure, retry_delay, trace_context

from .citations import attach_sources
from .compatibility import presentation
from .context import build_messages
from .evidence import TurnEvidence
from .facts import factual_payload
from .finance import action_reply, finance_actions, finance_ui_action, missing_finance_question, finance_inputs_complete
from .faq import try_answer
from .limited import handle_limit
from .model_client import ModelClient
from .quota import quota_context
from .registry import build_registry
from .tool_executor import ToolExecutor
from .energy_comparison import actions_for_comparison
from .scope import ScopeDecision, scope_messages, REFUSAL, CLARIFICATION, SERVICE_REPLIES
from .vehicle_facts import render as render_vehicle_facts, invalidate_fact_context
from .vehicle_groups import render_group
from .temporal import turn_time, date_reply
from .conversation_context import remember_read, finish_read_context, clarification_for

logger = logging.getLogger(__name__)
FALLBACK = "Mình chưa đủ dữ liệu đã xác minh để trả lời đầy đủ. Bạn có thể làm rõ yêu cầu hoặc thử lại nhé."
TECHNICAL_FAILURE = "Em chưa hoàn tất xử lý vì dịch vụ tư vấn gặp lỗi kỹ thuật. Hội thoại và các thông tin đã cung cấp vẫn được giữ; chị có thể thử lại câu hỏi này."


def scope_reply(old, message, reply, reason, calls, cfg, started):
    """End before tools, preserving workflow drafts and pending confirmations."""
    new = old.model_copy(deep=True)
    new.runtime, new.state_version = "native", 2
    new.history = (old.history + [{"role": "user", "content": message},
                                 {"role": "assistant", "content": reply}])[-cfg.max_history_turns * 2:]
    known_cost = sum(call["cost_usd"] or 0 for call in calls)
    cost = None if any(call["cost_usd"] is None for call in calls) else known_cost
    new.total_model_calls += len(calls)
    new.total_cost_usd += known_cost
    new.native_memory.update(last_stop_reason=reason,
                             cost_incomplete=old.native_memory.get("cost_incomplete", False) or cost is None)
    def tokens(key):
        return None if any(call[key] is None for call in calls) else sum(call[key] for call in calls)
    return attach_sources({
        "reply": reply, "intent": "out_of_scope" if reason == "out_of_scope" else "unclear",
        "source": "llm", "path": "llm", "mask": 0, "used_tools": [], "sources": [],
        "recommendations": [], "suggested_actions": [], "needs_handoff": bool(new.pending_handoff),
        "ticket_id": new.pending_handoff, "cost_usd": cost,
        "input_tokens": tokens("input_tokens"), "output_tokens": tokens("output_tokens"),
        "model": cfg.executor_model, "llm_calls": calls, "model_calls": len(calls),
        "model_call_count": len(calls), "model_calls_total": new.total_model_calls,
        "tool_steps": 0, "retry_count": 0, "clarify": reason == "scope_unclear",
        "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        "verifier_pass": reason != "scope_unavailable", "stop_reason": reason,
    }, new.model_dump())


def vehicle_fact_reply(old, message, result, executor, calls, cfg, started, retries=0, *, group=False):
    data = result.get("data") or {}
    ok = result["status"] == "ok"
    clarified = result["status"] == "needs_clarification"
    renderer = render_group if group else render_vehicle_facts
    reply = renderer(data) if ok or clarified else TECHNICAL_FAILURE
    reason = ("vehicle_group" if group else "vehicle_facts") if ok else "vehicle_fact_clarification" if clarified else "vehicle_fact_unavailable"
    metrics, state = scope_reply(old, message, reply, reason, calls, cfg, started)
    models, cards, sources = presentation(executor.invocations, suppress_cards=not group, answer_text=reply)
    verified = ok and TurnEvidence.collect(old, message, executor.invocations).check(reply)[0]
    if ok and not verified:
        metrics["reply"] = TECHNICAL_FAILURE
        state["history"][-1]["content"] = TECHNICAL_FAILURE
        reason = "vehicle_fact_verification_failed"
    metrics.update(intent="vehicle_info", source="catalog", path="tool", sources=sources if verified else [],
                   used_tools=[i["tool_name"] for i in executor.invocations if i["result"]["status"] == "ok"],
                   tool_steps=len(executor.invocations), retry_count=retries, clarify=clarified,
                   verifier_pass=verified or clarified, stop_reason=reason,
                   recommendations=cards if group and verified else [])
    state["native_memory"]["last_stop_reason"] = reason
    if verified:
        state["last_models"] = models or old.last_models
        requested_fields = executor.invocations[-1].get("arguments", {}).get("fields") if executor.invocations else None
        remember_read(state["native_memory"], data, group=group, requested_fields=requested_fields)
        if group:
            state["native_memory"].pop("fact_context", None)
        else:
            state["native_memory"]["fact_context"] = {"model": data["name"],
                "configuration": data["configuration"], "price_basis": data["price_basis"]}
    return attach_sources(metrics, state)


async def run_turn(old, message, progress_callback=None, *, client=None, registry=None):
    trace = trace_context.set(uuid4().hex)
    try:
        with turn_time():
            metrics, state = await _run_turn(old, message, progress_callback, client=client, registry=registry)
        finish_read_context(metrics, state)
        retries = sum(call.get("retry_index", 0) > 0 for call in metrics.get("llm_calls", []))
        metrics["transport_retry_count"] = retries
        metrics["retry_count"] = metrics.get("retry_count", 0) + retries
        audit("turn_complete", reason=metrics.get("stop_reason", metrics.get("path", "unknown")),
              status="ok" if metrics.get("verifier_pass") else "incomplete",
              model_calls=metrics.get("model_calls", 0), tool_steps=metrics.get("tool_steps", 0),
              transport_retries=retries)
        return metrics, state
    except asyncio.CancelledError:
        audit("turn_cancelled", reason="client_or_task_cancelled", status="cancelled")
        raise
    finally:
        trace_context.reset(trace)


async def _run_turn(old, message, progress_callback=None, *, client=None, registry=None):
    cfg = get_settings()
    started = time.perf_counter()
    registry = build_registry() if registry is None else registry
    faq_result = await try_answer(old, message, registry, cfg, progress_callback)
    if faq_result is not None:
        return attach_sources(*faq_result)
    executor = ToolExecutor(registry, cfg, old, message)
    finance_entry = (finance_ui_action.get() == "finance-assisted" and bool(executor.finance_draft)
                     and not executor.pending and not finance_inputs_complete(executor.finance_draft, executor.finance_contact))
    if old.native_memory.get("pending_action") and (executor.confirmed or executor.cancelled):
        return await handle_limit(old, message, cfg, executor, {"limited": False}, started)
    finance_preview = False
    skip_model = False
    reservation = None
    controller = quota_context.get() if cfg.native_window_quota_enabled and not skip_model else None
    if controller is not None:
        try:
            reservation, quota_info = controller.reserve(cfg)
        except Exception as exc:
            logger.warning("native_quota_unavailable error_type=%s", type(exc).__name__)
            return await handle_limit(old, message, cfg, executor, {"limited": True, "reason": "usage_service_unavailable"}, started)
        if reservation is None:
            return await handle_limit(old, message, cfg, executor, quota_info, started)
    messages = build_messages(old, message)
    calls, seen_batches = [], set()
    reply, stop_reason, verified, repairs = FALLBACK, "model_unavailable", False, 0
    failure_reason = None
    owned_client = client is None
    tools = [spec.definition() for spec in registry.values()]

    def emit(stage, status, label):
        if callable(progress_callback):
            progress_callback({"type": "progress", "stage": stage, "status": status, "label": label})

    def remaining():
        return cfg.agent_turn_timeout - (time.perf_counter() - started)

    evidence = TurnEvidence.collect(old, message, executor.invocations)
    evidence.finance_executor = executor

    def can_request():
        return (len(calls) < cfg.agent_max_rounds + cfg.llm_max_retries + 1
                and (reservation is None or reservation.remaining > 0)
                and remaining() > 0)

    async def request_once(*, repair=False, final=False, scope=False, retry_index=0):
        if not can_request():
            raise RuntimeError("model_request_budget_exhausted")
        allow_tools = not scope and not repair and not final and (reservation is None or reservation.remaining > 1)
        if reservation is not None and not reservation.consume():
            raise RuntimeError("quota_lease_expired")
        entry = {"model": cfg.executor_model, "stage": "scope" if scope else "repair" if repair else "tool_calling",
                 "input_tokens": None, "output_tokens": None, "cost_usd": None, "retry_index": retry_index}
        calls.append(entry)  # Count failed provider requests as well.
        call_started = time.perf_counter()
        try:
            result, usage = await asyncio.wait_for(
                client.complete(scope_messages(old, message) if scope else messages, [] if scope else tools,
                                timeout=min(cfg.llm_timeout_seconds, remaining()),
                                allow_tools=allow_tools, **({"scope": True} if scope else {})),
                timeout=max(0.001, min(cfg.llm_timeout_seconds, remaining())),
            )
        except asyncio.CancelledError:
            if reservation is not None:
                reservation.record_cost(None)
            audit("model_attempt_cancelled", stage=entry["stage"], attempt=retry_index + 1,
                  call_sequence=len(calls), reason="client_or_task_cancelled")
            raise
        except Exception as exc:
            if reservation is not None:
                reservation.record_cost(None)
            failure = classify_failure(exc)
            audit("model_attempt_failed", stage=entry["stage"], attempt=retry_index + 1,
                  call_sequence=len(calls), reason=failure.reason, http_status=failure.http_status,
                  error_type=type(exc).__name__, duration_ms=round((time.perf_counter() - call_started) * 1000, 2))
            raise
        entry.update(usage)
        if (entry["input_tokens"] is not None and entry["output_tokens"] is not None
                and cfg.executor_input_cost_per_million is not None
                and cfg.executor_output_cost_per_million is not None):
            entry["cost_usd"] = (
                entry["input_tokens"] * cfg.executor_input_cost_per_million
                + entry["output_tokens"] * cfg.executor_output_cost_per_million
            ) / 1_000_000
        if reservation is not None:
            reservation.record_cost(entry["cost_usd"])
        if not allow_tools and result.get("tool_calls"):
            raise ValueError("tools_returned_when_disabled")
        audit("model_attempt_complete", stage=entry["stage"], attempt=retry_index + 1,
              call_sequence=len(calls), duration_ms=round((time.perf_counter() - call_started) * 1000, 2))
        return result

    async def request(*, repair=False, final=False, scope=False):
        stage = "scope" if scope else "repair" if repair else "tool_calling"
        for retry_index in range(cfg.agent_model_max_retries + 1):
            try:
                return await request_once(repair=repair, final=final, scope=scope, retry_index=retry_index)
            except Exception as exc:
                failure = classify_failure(exc)
                delay = retry_delay(cfg, retry_index, failure)
                reason = ("permanent_error" if not failure.retryable else
                          "retry_limit" if retry_index >= cfg.agent_model_max_retries else
                          "provider_retry_after" if delay > cfg.agent_retry_max_delay else
                          "turn_deadline" if delay + .2 >= remaining() else
                          "call_budget" if not can_request() else None)
                if reason:
                    audit("model_retry_stopped", stage=stage, reason=reason, failure_reason=failure.reason,
                          error_type=type(exc).__name__, http_status=failure.http_status, attempt=retry_index + 1)
                    raise
                audit("model_retry_scheduled", stage=stage, reason=failure.reason,
                      attempt=retry_index + 2, delay_seconds=delay)
                await retry_sleep(delay)

    scope_passed = False
    scope_attempt = 0
    try:
        if owned_client and not skip_model:
            if not cfg.openai_api_key:
                raise ValueError("model_not_configured")
            client = ModelClient(cfg)
        emit("llm_executor", "running", "Đang xem yêu cầu tư vấn…")
        for scope_attempt in range(cfg.llm_max_retries + 1):
            raw_understanding = await request(scope=True)
            try:
                understanding = ScopeDecision.model_validate_json(raw_understanding.get("content") or "")
                break
            except ValidationError:
                audit("scope_validation_failed", stage="scope", reason="invalid_scope_response", attempt=scope_attempt + 1)
                if scope_attempt >= cfg.llm_max_retries or not can_request():
                    raise
                logger.warning("advisor_scope_schema_retry")
        decision = understanding.decision
        if decision != "in_scope":
            emit("llm_executor", "complete", "Đã xử lý yêu cầu.")
            return scope_reply(old, message, REFUSAL if decision == "out_of_scope" else clarification_for(old.native_memory, CLARIFICATION),
                               "out_of_scope" if decision == "out_of_scope" else "scope_unclear",
                               calls, cfg, started)
        scope_passed = True
        if (understanding.date_request is not None and understanding.fact_request is None
                and understanding.service_inquiry is None and understanding.group_request is None):
            emit("llm_executor", "complete", "Đã tra ngày giờ hệ thống.")
            metrics, state = scope_reply(old, message, date_reply(understanding.date_request),
                                        "server_clock", calls, cfg, started)
            metrics.update(intent="date_time", source="server_clock", retry_count=scope_attempt)
            return metrics, state
        if understanding.service_inquiry is not None:
            emit("llm_executor", "complete", "Đã giải đáp yêu cầu.")
            metrics, state = scope_reply(old, message, SERVICE_REPLIES[understanding.service_inquiry],
                                        "service_inquiry", calls, cfg, started)
            metrics.update(intent="service_inquiry", retry_count=scope_attempt)
            return metrics, state
        group = understanding.group_request is not None
        lookup_tool = "list_vehicle_models" if group else "get_vehicle_facts"
        if (group or understanding.fact_request is not None) and lookup_tool in registry:
            if group:
                args = understanding.group_request.model_dump()
            else:
                plan = understanding.fact_request
                model = plan.model or (old.last_models[0] if len(old.last_models) == 1 else None)
                if model is None:
                    result = {"status": "needs_clarification", "data": {
                        "status": "needs_clarification", "message": "Chị muốn hỏi thông tin của mẫu xe nào? Chị gửi tên xe hoặc chọn một mẫu đang xem nhé."}}
                    return vehicle_fact_reply(old, message, result, executor, calls, cfg, started, scope_attempt)
                args = {**plan.model_dump(), "model": model}
            emit("tools", "running", "Đang tra cứu danh mục xe…")
            for attempt in range(2):
                result = await executor.execute({"id": f"catalog-facts-{attempt}", "type": "function", "function": {
                    "name": lookup_tool, "arguments": json.dumps(args, ensure_ascii=False)}}, remaining=remaining())
                if (result["status"] != "unavailable" or result.get("error") not in {"tool_timeout", "tool_failed"}
                        or attempt or remaining() <= .2 or len(executor.invocations) >= cfg.max_tool_steps):
                    break
                audit("read_retry_scheduled", stage="vehicle_facts", tool=lookup_tool,
                      reason=result["error"], attempt=2, delay_seconds=.15)
                await asyncio.sleep(.15)
            emit("tools", "complete" if result["status"] == "ok" else "error", "Đã tra cứu thông tin xe." if result["status"] == "ok" else "Chưa hoàn tất tra cứu.")
            emit("llm_executor", "complete", "Đã xử lý yêu cầu.")
            return vehicle_fact_reply(old, message, result, executor, calls, cfg, started, attempt + scope_attempt, group=group)
        if executor.contact_updated or finance_ui_action.get() in {"finance-assisted", "finance-retry"}:
            finance_preview = await executor.prepare_complete_finance()
        skip_model = finance_entry or finance_preview
        for round_index in range(0 if skip_model else cfg.agent_max_rounds):
            if not can_request():
                stop_reason = "budget_or_deadline"
                break
            emit("llm_executor", "running", "Đang tìm thông tin để tư vấn…")
            answer = await request(final=round_index == cfg.agent_max_rounds - 1)
            batch = answer.get("tool_calls") or []
            if batch:
                ids = [call.get("id") for call in batch]
                if (len(batch) > cfg.max_tool_steps or not all(isinstance(i, str) and i for i in ids)
                        or len(set(ids)) != len(ids)
                        or any(call.get("type") != "function"
                               or not isinstance(call.get("function", {}).get("name"), str)
                               or not isinstance(call.get("function", {}).get("arguments"), str)
                               for call in batch)):
                    stop_reason = "invalid_tool_protocol"
                    break
                fingerprint = json.dumps([call["function"] for call in batch], sort_keys=True)
                if fingerprint in seen_batches:
                    stop_reason = "no_progress"
                    break
                seen_batches.add(fingerprint)
                messages.append({"role": "assistant", "content": answer.get("content"), "tool_calls": batch})
                for call in batch:
                    emit("tools", "running", "Đang tra cứu và đối chiếu thông tin…")
                    result = await executor.execute(call, remaining=remaining())
                    messages.append({"role": "tool", "tool_call_id": call["id"],
                                     "content": json.dumps(result, ensure_ascii=False, default=str)})
                emit("tools", "complete", "Đã có thông tin để tư vấn.")
                if len(batch) == 1 and batch[0]["function"]["name"] in {"get_vehicle_facts", "list_vehicle_models"}:
                    return vehicle_fact_reply(old, message, executor.invocations[-1]["result"],
                                              executor, calls, cfg, started,
                                              group=batch[0]["function"]["name"] == "list_vehicle_models")
                if executor.energy_result is not None:
                    stop_reason = "energy_comparison"
                    break
                if any(call["function"]["name"] == "prepare_finance_options" for call in batch):
                    if await executor.prepare_complete_finance():
                        finance_preview, stop_reason = True, "finance_action"
                        break
                if any(call["function"]["name"] == "create_finance_request" for call in batch) and (
                        executor.lead or executor.finance_error or (executor.pending and executor.pending.get("tool_name") == "create_finance_request")):
                    stop_reason = "finance_action"
                    break
                continue
            draft = answer.get("content") or ""
            verified, failures = evidence.check(draft)
            if not verified:
                logger.info("native_verification_failed failures=%s", failures)
            if not verified and cfg.llm_max_retries and can_request():
                messages.extend([
                    {"role": "assistant", "content": draft},
                    {"role": "system", "content": evidence.repair_instruction(failures)},
                ])
                repairs += 1
                repaired = await request(repair=True)
                draft = repaired.get("content") or ""
                verified = not repaired.get("tool_calls") and evidence.check(draft)[0]
            if verified:
                reply, stop_reason = draft, "completed"
            else:
                stop_reason = "verification_failed"
                partial = evidence.partial_reply()
                if partial and evidence.check(partial)[0]:
                    reply, verified, stop_reason = partial, True, "partial_verified"
            break
        else:
            stop_reason = "max_rounds"
    except Exception as exc:
        if not scope_passed:
            logger.warning("advisor_scope_unavailable error_type=%s", type(exc).__name__)
            emit("llm_executor", "error", "Chưa xử lý được yêu cầu tư vấn.")
            return scope_reply(old, message, TECHNICAL_FAILURE, "scope_unavailable", calls, cfg, started)
        stop_reason = "provider_or_runtime_error"
        safe_codes = {"model_not_configured", "tools_returned_when_disabled", "quota_lease_expired",
                      "incomplete_model_response", "incomplete_model_response:length",
                      "incomplete_model_response:content_filter", "incomplete_model_response:empty_choices",
                      "incomplete_model_response:unknown"}
        failure_reason = str(exc) if isinstance(exc, ValueError) and str(exc) in safe_codes else type(exc).__name__
        reply = TECHNICAL_FAILURE
        logger.warning("native_agent_failed error_type=%s reason=%s", type(exc).__name__, failure_reason)
    finally:
        if reservation is not None:
            try:
                reservation.close()
            except Exception:
                logger.warning("native_quota_release_failed")
        if owned_client and client is not None:
            try:
                await client.close()
            except Exception:
                logger.warning("native_client_close_failed")

    if executor.energy_result is not None:
        energy_reply = executor.energy_result["reply"]
        if evidence.check(energy_reply)[0]:
            reply, verified, stop_reason = energy_reply, True, "energy_comparison"
        else:
            logger.warning("energy_reply_verification_failed failures=%s", evidence.check(energy_reply)[1])
    if executor.energy_result is None and not finance_preview and any(item["tool_name"] == "prepare_finance_options" and item["result"]["status"] == "ok"
                                   for item in executor.invocations):
        finance_preview = await executor.prepare_complete_finance()
    if finance_preview:
        verified, stop_reason = True, "finance_action"
    elif finance_entry and executor.energy_result is None:
        reply, verified, stop_reason = missing_finance_question(executor.finance_draft, executor.finance_contact), True, "finance_collecting"
    elif (finance_ui_action.get() is not None and executor.finance_mode == "assisted"
          and stop_reason not in {"completed", "energy_comparison"} and not executor.pending and not executor.lead):
        updated_draft = any(item["tool_name"] == "prepare_finance_options" and item["result"]["status"] == "ok"
                            for item in executor.invocations)
        if updated_draft:
            reply = "Thông tin đã có vẫn được giữ. " + missing_finance_question(executor.finance_draft, executor.finance_contact)
        else:
            reply = "Em chưa xử lý xong thông tin chị vừa gửi. Chị chọn “Thử lại bước này” để em tiếp tục từ tin nhắn đó; bản nháp vẫn được giữ và chưa gửi yêu cầu."
        verified, stop_reason = True, "finance_collecting"
        executor.finance_retry = not updated_draft or finance_inputs_complete(executor.finance_draft, executor.finance_contact)
    finance_reply = action_reply(executor) if executor.energy_result is None or executor.lead or executor.finance_error else None
    if finance_reply:
        reply, verified = finance_reply, True
    elif executor.pending and executor.energy_result is None:
        # Confirmation is a server-controlled state transition, never a claim
        # that the model can use to create a write without a user's next turn.
        summary = executor.pending["arguments"]["summary"]
        reply = f'Bạn xác nhận chuyển yêu cầu sau đến nhân viên không: “{summary}”? Trả lời “xác nhận” hoặc “hủy”.'
        verified = True
    elif executor.ticket:
        reply = "Đã ghi nhận yêu cầu của bạn để nhân viên hỗ trợ tiếp."
        verified = True

    models, recommendations, sources = presentation(executor.invocations, suppress_cards=executor.finance_mode == "assisted", answer_text=reply)
    selected = [item["tool_name"] for item in executor.invocations
                if item["result"]["status"] in {"ok", "success", "estimate"}]
    contextual = [item["tool_name"] for item in executor.invocations
                  if factual_payload(item) is not None]
    intent = registry[contextual[-1]].intent if contextual else "unclear"
    known_cost = sum(call["cost_usd"] or 0 for call in calls)
    cost = None if any(call["cost_usd"] is None for call in calls) else known_cost
    new = old.model_copy(deep=True)
    new.runtime, new.state_version = "native", 2
    new.history = (old.history + [{"role": "user", "content": message},
                                  {"role": "assistant", "content": reply}])[-cfg.max_history_turns * 2:]
    new.last_models = models or old.last_models
    invalidate_fact_context(new.native_memory, models)
    new.native_memory.update({"pending_action": executor.pending, "last_stop_reason": stop_reason,
                         "last_error_reason": failure_reason, "energy_draft": executor.energy_draft,
                         "finance_draft": executor.finance_draft,
                         "finance_contact": executor.finance_contact,
                         "finance_mode": executor.finance_mode,
                         "cost_incomplete": old.native_memory.get("cost_incomplete", False) or cost is None})
    new.pending_clarification = None
    new.pending_handoff = executor.ticket["id"] if executor.ticket else old.pending_handoff
    new.total_model_calls += len(calls)
    new.total_cost_usd += known_cost
    emit("llm_executor", "complete" if verified else "error", "Đã xử lý yêu cầu." if verified else "Chưa đủ dữ liệu đã xác minh.")
    logger.info("native_agent_complete stop_reason=%s model_calls=%s tool_steps=%s",
                stop_reason, len(calls), len(executor.invocations))

    def tokens(key):
        return None if any(call[key] is None for call in calls) else sum(call[key] for call in calls)

    return attach_sources({
        "reply": reply, "intent": intent, "source": "llm", "path": "llm", "mask": 0,
        "suggested_actions": (actions_for_comparison(executor.energy_result) if executor.energy_result and not executor.lead
                              else finance_actions(executor)),
        "needs_handoff": bool(new.pending_handoff), "ticket_id": new.pending_handoff,
        "used_tools": selected, "sources": sources, "recommendations": recommendations,
        "cost_usd": cost, "input_tokens": tokens("input_tokens"), "output_tokens": tokens("output_tokens"),
        "model": cfg.executor_model, "llm_calls": calls, "model_calls": len(calls),
        "model_call_count": len(calls), "model_calls_total": new.total_model_calls,
        "tool_steps": len(executor.invocations), "retry_count": repairs + scope_attempt,
        "clarify": bool(executor.pending), "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        "verifier_pass": verified, "stop_reason": stop_reason,
    }, new.model_dump())
