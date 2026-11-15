import logging
import re
import time
from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.config import get_settings
from app.executor import phrase
from app.guardrails import validate_tool_call
from app.nlu.classifier import (
    FakeIntentClassifier,
    IntentClassifier,
    UnavailableIntentClassifier,
    build_intent_classifier,
)
from app.nlu.normalize import is_english, normalize
from app.nlu.rules import route
from app.nlu.schema import AmountRole, BudgetKind, ConversationState, IntentResult, ResultSource
from app.nlu.slots import (
    compute_mask,
    confirm_pending_amount,
    detect_complaint,
    extract_slots,
    merge_slots,
    needs_amount_clarification,
)
from app.nlu.workflow import (
    clarification_for_plan,
    detect_quick_menu,
    quick_menu_reply,
    recommendation_plan,
)
from app.telemetry import current_request_id
from app.observability import traced
from app.templates import reply_for, reply_in_english
from app.tools import catalog as tools
from app.tools.hitl import HandoffStore, create_complaint_ticket, handoff_to_human
from app.verifier import verify

logger = logging.getLogger(__name__)
QUEUE = HandoffStore()
CLASSIFIER: IntentClassifier = build_intent_classifier()


def _validate_tool(name, **arguments):
    """Fail closed at the tool boundary; logs never contain caller supplied values."""
    try:
        return validate_tool_call(name, arguments)
    except Exception as exc:
        logger.warning("tool_call_blocked tool=%s error_type=%s", name, type(exc).__name__)
        raise


def _safe_verify(draft, evidence):
    try:
        return verify(draft, evidence)
    except Exception as exc:
        logger.error("verifier_error request_id=%s error_type=%s", current_request_id(), type(exc).__name__)
        return False, ["verifier_error"]


def _collect_sources(value):
    found = []
    def walk(item):
        if isinstance(item, dict):
            source = item.get("source")
            if isinstance(source, dict) and source.get("file") and (source.get("id") or source.get("record_id")):
                source_ref = {
                    "file": source["file"],
                    "record_id": source.get("record_id", source.get("id")),
                    "field": source.get("field"),
                }
                if source_ref not in found:
                    found.append(source_ref)
            sources = item.get("sources")
            if isinstance(sources, list):
                for ref in sources:
                    if isinstance(ref, dict) and ref.get("file") and (ref.get("id") or ref.get("record_id")):
                        source_ref = {
                            "file": ref["file"], "record_id": ref.get("record_id", ref.get("id")),
                            "field": ref.get("field"),
                        }
                        if source_ref not in found:
                            found.append(source_ref)
            for child in item.values():
                walk(child)
        elif isinstance(item, list):
            for child in item:
                walk(child)
    walk(value)
    return found


@traced("advisor.legacy.tool", kind="tool")
def _run_tool(name, function, *args, **kwargs):
    started = time.perf_counter()
    try:
        output = function(*args, **kwargs)
        status = output.get("status", "success") if isinstance(output, dict) else "success"
        logger.info("tool_call request_id=%s tool=%s status=%s duration_ms=%.2f", current_request_id(), name, status, (time.perf_counter() - started) * 1000)
        return output
    except Exception as exc:
        logger.warning(
            "tool_call_failed request_id=%s tool=%s error_type=%s duration_ms=%.2f",
            current_request_id(), name, type(exc).__name__, (time.perf_counter() - started) * 1000,
        )
        return {"status": "unavailable", "error": {"code": "tool_unavailable"}}


class GraphState(TypedDict, total=False):
    session_id: str
    message: str
    normalized: dict
    classification: IntentResult
    source: str
    slots: dict
    last_models: list
    history: list
    pending_clarification: dict | None
    total_cost_usd: float
    total_model_calls: int
    clarify: bool
    missing: list
    tool_results: dict
    used_tools: list
    reply: str
    verifier_pass: bool
    mask: int
    model_calls_delta: int
    executor_usage: dict
    executor_used: bool
    retry_count: int
    tool_steps: int
    slot_classification: dict
    clear_recommendation_slots: bool
    intent_fallback_usage: dict
    jev_attempted: bool
    progress_callback: object


def _emit_progress(state, stage: str, status: str, label: str) -> None:
    callback = state.get("progress_callback")
    if callable(callback):
        callback({"type": "progress", "stage": stage, "status": status, "label": label})


def _resolve_pending_recommendation_budget(current_slots, pending, text: str):
    """Resolve one otherwise ambiguous amount from a pending budget question."""
    if pending.get("intent") != "recommend_vehicle" or "budget" not in pending.get("missing", []):
        return current_slots
    if detect_complaint(text):
        return current_slots
    explicit_task = route(text)
    if explicit_task and explicit_task.intent.value != "recommend_vehicle":
        return current_slots
    if len(current_slots.amount_candidates) != 1:
        return current_slots
    candidate = current_slots.amount_candidates[0]
    if candidate.role != AmountRole.unknown:
        return current_slots
    plain = normalize(text)["plain"]
    if any(
        marker in plain
        for marker in (
            "thang", "monthly", "tra gop", "dat coc", "tien coc", "coc truoc",
        )
    ):
        return current_slots

    resolved = candidate.model_copy(update={
        "role": AmountRole.purchase,
        "budget_kind": BudgetKind.purchase,
    })
    values = current_slots.model_dump()
    values.update(
        amount_candidate_million=candidate.value_million,
        amount_candidates=[resolved],
        amount_role=AmountRole.purchase,
        budget_million=candidate.value_million,
        budget_kind=BudgetKind.purchase,
    )
    return current_slots.__class__.model_validate(values)


def _llm_intent_fallback(text: str, state: dict):
    """Use the configured GPT classifier only when Jev cannot resolve intent."""
    settings = get_settings()
    if isinstance(CLASSIFIER, FakeIntentClassifier) or not settings.openai_api_key.strip():
        return None
    jev_calls = int(not isinstance(CLASSIFIER, UnavailableIntentClassifier))
    if (
        # Do not start GPT when Jev consumed the final model call in this session.
        state.get("total_model_calls", 0) + jev_calls >= settings.max_model_calls_per_conversation
        or state.get("total_cost_usd", 0) >= settings.max_cost_per_conversation_usd
    ):
        return None
    from app.nlu.intent_llm import classify

    classification, usage = classify(text)
    if classification.intent.value != "unclear" and classification.confidence >= settings.intent_confidence_min:
        return classification, usage
    return None, usage


def _intent(state):
    text = state["message"]
    prior = state.get("slots", {})
    pending = state.get("pending_clarification") or {}
    current_slots = _resolve_pending_recommendation_budget(extract_slots(text), pending, text)
    merged_for_routing = merge_slots(prior, current_slots)
    pre_mask = compute_mask(merged_for_routing)
    complaint_signal = detect_complaint(text)
    amount_role_unknown = needs_amount_clarification(current_slots)
    safety_classification_required = complaint_signal or amount_role_unknown
    normalized_text = normalize(text)["plain"]
    last_assistant_msg = ""
    for h in reversed(state.get("history", [])):
        if h.get("role") == "assistant":
            last_assistant_msg = h.get("content", "")
            break

    is_affirmative = normalized_text.strip() in ("co", "co chu", "vang", "da", "u", "ok", "oke", "duoc", "co nha")
    if is_affirmative and any(marker in normalize(last_assistant_msg)["plain"] for marker in ("tim hieu chi tiet mau nao", "tim hieu them ve mau nao", "tim hieu mau nao", "goi y cac mau phu hop")):
        return {
            "classification": IntentResult(
                intent="recommend_vehicle",
                confidence=1.0,
                reason="affirmative_model_exploration",
                source="rule",
            ),
            "source": "rule",
            "pre_mask": pre_mask,
        }

    # already chosen to view the previous recommendation. That choice clears
    # the one-turn clarification, but the saved recommendation remains proof
    # that old recommendation slots must not seed a new intake.
    if (
        prior.get("_last_recommendation_reply")
        and not safety_classification_required
        and any(marker in normalized_text for marker in (
            "nhu cau moi", "tu van moi", "bat dau moi", "bat dau lai",
        ))
    ):
        return {
            "classification": IntentResult(
                intent="recommend_vehicle", confidence=1,
                reason="recommendation_reentry_new", missing=["new_recommendation"], source="rule",
            ),
            "source": "rule", "pre_mask": 0, "clear_recommendation_slots": True,
        }

    # If a prior recommendation exists and the user asks for other/different models
    # without specifying new criteria, ask whether they want different models within the current budget or reset to a new need.
    has_any_new_slot = (
        current_slots.budget_million is not None
        or current_slots.daily_km is not None
        or current_slots.user_type is not None
    )
    is_general_other_request = any(marker in normalized_text for marker in (
        "loai xe khac", "dong xe khac", "xe khac", "mau khac", "chon xe khac", "chon loai xe khac", "tu van xe khac"
    )) and not any(m in normalized_text for m in ("ngoai xe", "tru xe", "khong phai xe", "ngoai mau", "tru mau"))
    if (
        prior.get("_last_recommendation_reply")
        and not safety_classification_required
        and is_general_other_request
        and not has_any_new_slot
    ):
        return {
            "classification": IntentResult(
                intent="recommend_vehicle", confidence=1,
                reason="recommendation_reentry_choice", source="rule",
            ),
            "source": "rule", "pre_mask": pre_mask,
        }

    # A user returning to vehicle advice after an unclear turn may mean either
    # the old recommendations or a new need. Ask which before reusing old slots.
    if (
        pending.get("intent") == "unclear"
        and prior.get("_last_recommendation_reply")
        and not safety_classification_required
    ):
        explicit_task = route(text)
        if explicit_task and explicit_task.intent.value == "recommend_vehicle":
            return {
                "classification": IntentResult(
                    intent="recommend_vehicle", confidence=1,
                    reason="recommendation_reentry_choice", source="rule",
                ),
                "source": "rule", "pre_mask": pre_mask,
            }

    if pending.get("intent") == "recommendation_reentry":
        has_new_slot_input = (
            current_slots.budget_million is not None
            or current_slots.daily_km is not None
            or current_slots.user_type is not None
        )
        is_alt = any(marker in normalize(text)["plain"] for marker in (
            "mau khac", "xe khac", "ngoai", "khong phai", "tru", "them mau", "vai mau", "con mau nao", "doi thanh", "ngan sach"
        ))
        if has_new_slot_input or is_alt:
            return {
                "classification": IntentResult(
                    intent="recommend_vehicle", confidence=1,
                    reason="recommendation_slot_update", source="rule",
                ),
                "source": "rule", "pre_mask": pre_mask,
            }
        if any(marker in normalize(text)["plain"] for marker in ("xem lai", "show lai", "goi y cu", "tu van dot roi")):
            reason = "recommendation_reentry_show"
        elif any(marker in normalize(text)["plain"] for marker in ("nhu cau moi", "tu van moi", "bat dau moi", "dat lai", "reset", "doi ngan sach", "doi quang duong", "nhu cau khac")):
            return {
                "classification": IntentResult(
                    intent="recommend_vehicle", confidence=1,
                    reason="recommendation_reentry_new", missing=["new_recommendation"], source="rule",
                ),
                "source": "rule", "pre_mask": 0, "clear_recommendation_slots": True,
            }
        elif any(marker in normalize(text)["plain"] for marker in ("tiep tuc", "nhu cau cu", "nhu cu", "cung tam gia", "cung muc gia", "tam gia nay")):
            reason = "recommendation_reentry_continue"
        else:
            reason = "recommendation_reentry_choice"
        return {
            "classification": IntentResult(
                intent="recommend_vehicle", confidence=1, reason=reason, source="rule",
            ),
            "source": "rule", "pre_mask": pre_mask,
        }
    menu_action = None if safety_classification_required else detect_quick_menu(text)
    if menu_action:
        return {
            "classification": IntentResult(
                intent="unclear", confidence=1, reason=f"quick_menu:{menu_action}", source="rule"
            ),
            "source": "rule",
            "pre_mask": pre_mask,
        }
    if (
        not safety_classification_required
        and prior.get("_last_intent") == "recommend_vehicle"
        and not current_slots.model
        and any(x in normalized_text for x in ("tra gop", "gop hang thang", "installment"))
        and not any(x in normalized_text for x in ("dang ky", "lam ho so", "apply", "sign up"))
    ):
        return {
            "classification": IntentResult(
                intent="recommend_vehicle",
                confidence=1.0,
                reason="recommendation_installment_inquiry",
                source="rule",
            ),
            "source": "rule",
            "pre_mask": pre_mask,
        }
    found = None if safety_classification_required else route(text)
    hard_rule = found is not None and any((
        found.reason.startswith("Prompt injection"), found.reason.startswith("Unsafe vehicle"),
        found.reason.startswith("Crisis response"), found.reason.startswith("Discount, guarantees"),
    ))
    if hard_rule:
        return {"classification": found, "source": "rule", "pre_mask": pre_mask}
    t = normalize(text)["plain"]

    if (
        not safety_classification_required
        and pending.get("intent") == "recommend_vehicle"
        and "user_type" in pending.get("missing", [])
        and current_slots.user_type is None
    ):
        settings = get_settings()
        can_call_jev = (
            state.get("total_model_calls", 0) < settings.max_model_calls_per_conversation
            and state.get("total_cost_usd", 0) < settings.max_cost_per_conversation_usd
        )
        slot_result = {
            "slot": "user_type", "value": None, "confidence": 0.0,
            "source": getattr(CLASSIFIER.source, "value", str(CLASSIFIER.source)),
        }
        if can_call_jev:
            _emit_progress(state, "jev_slot_classifier", "running", "Đang tìm hiểu nhu cầu sử dụng xe của chị…")
            try:
                slot_prediction = CLASSIFIER.classify_user_type(
                    text,
                    {"slots": prior, "pending_clarification": pending},
                )
                slot_result.update(
                    value=slot_prediction.user_type.value if slot_prediction.user_type else None,
                    confidence=slot_prediction.confidence,
                    probabilities=slot_prediction.probabilities,
                )
                if (
                    slot_prediction.user_type is not None
                    and slot_prediction.confidence >= settings.intent_confidence_min
                ):
                    resolved_type = slot_prediction.user_type
                    return {
                        "classification": IntentResult(
                            intent="recommend_vehicle", confidence=1,
                            slots={"user_type": resolved_type},
                            reason="jev_slot:user_type_resolved", source="rule",
                        ),
                        "source": "rule",
                        "pre_mask": compute_mask(merge_slots(
                            prior, current_slots.model_copy(update={"user_type": resolved_type})
                        )),
                        "model_calls_delta": int(
                            CLASSIFIER.source == ResultSource.jev
                            and not isinstance(CLASSIFIER, UnavailableIntentClassifier)
                        ),
                        "slot_classification": slot_result,
                    }
                _emit_progress(state, "jev_slot_classifier", "clarify", "Cần hỏi thêm về nhu cầu sử dụng xe.")
            except Exception as exc:
                slot_result.update(error_type=type(exc).__name__)
                logger.warning("user_type_slot_classification_failed error_type=%s", type(exc).__name__)
                _emit_progress(state, "jev_slot_classifier", "error", "Chưa xác định được nhu cầu sử dụng xe; cần hỏi thêm.")
        else:
            slot_result["status"] = "model_budget_exhausted"
            _emit_progress(state, "jev_slot_classifier", "skipped", "Cần hỏi thêm trước khi tiếp tục tư vấn.")
        return {
            "classification": IntentResult(
                # The recommendation intent comes from the pending workflow;
                # only the slot decision was uncertain, and is tracked separately.
                intent="recommend_vehicle", confidence=1,
                reason="slot_unclear:user_type", source=CLASSIFIER.source,
            ),
            "source": getattr(CLASSIFIER.source, "value", str(CLASSIFIER.source)),
            "pre_mask": pre_mask,
            "model_calls_delta": int(
                can_call_jev and CLASSIFIER.source == ResultSource.jev
                and not isinstance(CLASSIFIER, UnavailableIntentClassifier)
            ),
            "slot_classification": slot_result,
        }

    # A newly recognized recommendation slot, or an answer to an outstanding
    # recommendation question, enters deterministic intake. Previously stored
    # slots alone must not turn an unrelated utterance into another request.
    # Complaints and unresolved amounts still take precedence above.
    if (
        not complaint_signal
        and amount_role_unknown
        and pending.get("intent") == "recommend_vehicle"
    ):
        return {
            "classification": IntentResult(
                intent="recommend_vehicle", confidence=1,
                reason="pending_recommendation_amount_role", source="rule",
            ),
            "source": "rule",
            "pre_mask": pre_mask,
        }
    if (
        not safety_classification_required
        and (pre_mask & 0b0111)
        and (
            pending.get("intent") == "recommend_vehicle"
            or current_slots.user_type is not None
            or current_slots.budget_kind == BudgetKind.purchase
            or current_slots.daily_km is not None
        )
    ):
        return {
            "classification": IntentResult(
                intent="recommend_vehicle",
                confidence=1,
                reason="recommendation_slot_intake",
                source="rule",
            ),
            "source": "rule",
            "pre_mask": pre_mask,
        }
    has_other_known_slot = bool(
        current_slots.user_type is not None
        or current_slots.budget_million is not None
        or current_slots.daily_km is not None
        or current_slots.needs
        or current_slots.models
        or current_slots.model
    )
    if (
        not safety_classification_required
        and not has_other_known_slot
        and pending.get("intent") == "installment_info"
    ):
        # Preserve the clarification topic when the user says the request is
        # about general availability rather than naming a model to calculate.
        general_policy = any(
            phrase in t
            for phrase in (
                "chinh sach chung", "chua chon mau xe", "chua co mau xe",
                "khong chon mau xe", "hoi chung", "hoi ve chinh sach",
            )
        )
        if general_policy:
            return {
                "classification": IntentResult(
                    intent="installment_info", confidence=1,
                    reason="installment_policy:general", source="rule",
                ),
                "source": "rule",
            }
        # The previous turn explicitly asked for a model. Treat this turn as
        # the answer to that question instead of classifying it as a new intent.
        model_name = re.sub(
            r"^(?:(?:vinfast|mau xe la|ten xe la|mau xe|ten xe)\s*)+", "", t
        ).strip(" .!?\t\n")
        if model_name:
            return {
                "classification": IntentResult(
                    intent="installment_info", confidence=0.95,
                    slots={"model": model_name},
                    reason="pending installment model supplied", source="rule",
                ),
                "source": "rule",
            }
    if (
        not safety_classification_required
        and not has_other_known_slot
        and pending.get("intent") in {"vehicle_info", "compare_with_gasoline"}
        and "model" in pending.get("missing", [])
    ):
        model_name = re.sub(
            r"^(?:(?:vinfast|mau xe la|ten xe la|mau xe|ten xe)\s*)+", "", t
        ).strip(" .!?\t\n")
        if model_name:
            return {
                "classification": IntentResult(
                    intent=pending["intent"], confidence=0.95,
                    slots={"model": model_name},
                    reason="pending model supplied", source="rule",
                ),
                "source": "rule",
            }
    if not safety_classification_required and pending.get("intent") == "recommend_vehicle":
        from app.nlu.slots import confirm_pending_amount

        if prior.get("_amount_role_pending") and confirm_pending_amount(prior, text) is not None:
            return {
                "classification": IntentResult(
                    intent="recommend_vehicle", confidence=0.95,
                    reason="pending clarification answered", source="rule",
                ),
                "source": "rule",
            }
    if not safety_classification_required and pending.get("intent") == "find_showroom":
        location = re.sub(r"^(?:(?:sang|den|o|tai|gan|khu vuc|tinh|tp\.?|thanh pho)\s+)+", "", t).strip(" .!?\t\n")
        if location:
            return {
                "classification": IntentResult(
                    intent="find_showroom",
                    slots={"location": location},
                    confidence=0.95,
                    reason="explicit location update",
                    source="rule",
                ),
                "source": "rule",
            }
    if not safety_classification_required and prior.get("_last_intent") == "find_showroom":
        match = re.search(r"(?:sang|den|o|tai|gan|khu vuc)\s+([\wÀ-ỹ ]+?)[?.!]*$", text, re.I)
        candidate = match.group(1).strip() if match else None
        if not candidate and not any(has(t, x) for x in ("xe", "gia", "tra gop", "dat coc", "pin", "bao hanh", "so sanh")):
            clean_cand = re.sub(r"^(?:(?:o|tai|gan|khu vuc|tinh|tp\.?|thanh pho)\s+)+", "", text).strip(" .!?\t\n")
            if clean_cand and len(clean_cand) <= 50:
                candidate = clean_cand
        if candidate:
            return {
                "classification": IntentResult(
                    intent="find_showroom",
                    slots={"location": candidate},
                    confidence=0.95,
                    reason="explicit location update",
                    source="rule",
                ),
                "source": "rule",
            }
    if not safety_classification_required and any(x in t for x in ("luc dau minh noi gi", "ban dau minh noi gi", "minh da noi gi")):
        return {
            "classification": IntentResult(intent="smalltalk", confidence=1, reason="history recall", source="rule"),
            "source": "rule",
        }
    if not safety_classification_required and state.get("last_models") and any(x in t for x in ("mau den", "mau do", "cai do", "no")):
        return {
            "classification": IntentResult(
                intent="vehicle_info",
                slots={"model": state["last_models"][-1]},
                confidence=0.9,
                reason="resolved from session memory",
                source="rule",
            ),
            "source": "rule",
        }
    if (
        not safety_classification_required
        and prior.get("_last_intent") == "recommend_vehicle"
        and prior.get("_last_recommendation_reply")
        and not (pending.get("intent") == "recommend_vehicle" and pending.get("missing"))
    ):
        affirmative_words = {
            "co", "da co", "vang", "vang a", "duoc", "duoc chu", "co chu", "oke", "ok",
            "co the", "muon", "co muon", "dong y", "duoc a", "da duoc", "chac chan", "dung", "dung roi",
        }
        negative_words = {
            "khong", "da khong", "chua", "chua co", "khong co", "ko", "k", "khong muon", "khong duoc", "khong a",
        }
        is_aff = t in affirmative_words or any(phrase in t for phrase in ("co cho sac", "sac o nha duoc", "sac tai nha duoc", "co the sac", "sac duoc", "co cho de sac"))
        is_neg = t in negative_words or any(phrase in t for phrase in ("khong co cho sac", "khong sac duoc tai nha", "khong co cho de sac", "chua co cho sac"))

        if is_aff or is_neg:
            feedback_val = "affirmative" if is_aff else "negative"
            return {
                "classification": IntentResult(
                    intent="recommend_vehicle",
                    confidence=1.0,
                    reason=f"consultative_feedback:{feedback_val}",
                    source="rule",
                ),
                "source": "rule",
                "pre_mask": pre_mask,
            }
    settings = get_settings()
    if state.get("total_model_calls", 0) >= settings.max_model_calls_per_conversation or state.get(
        "total_cost_usd", 0
    ) >= settings.max_cost_per_conversation_usd:
        _emit_progress(state, "rule_based", "complete", "Cần làm rõ thêm yêu cầu của chị.")
        return {
            "classification": found or IntentResult(
                intent="unclear", confidence=0, reason="jev_pending:model_budget_exhausted",
                missing=["intent"], source=ResultSource.jev,
            ),
            "source": ResultSource.jev.value,
            "model_calls_delta": 0,
        }
    # Intent-level Jev is called after deterministic intent rules and continuations.
    # A separate pending-slot fallback runs above when the workflow asks for it.
    # Complaint signals intentionally bypass recommendation rules and reach Jev.
    _emit_progress(state, "rule_based", "complete", "Đang tìm hiểu yêu cầu để tư vấn phù hợp…")
    _emit_progress(
        state, "jev_classifier", "running",
        "Đang tìm hiểu yêu cầu của chị…",
    )
    try:
        classifier_started = time.perf_counter()
        prediction = CLASSIFIER.classify(
            text,
            {"slots": prior, "last_models": state.get("last_models", []),
             "rule_hint": ({"intent": found.intent.value, "reason": found.reason} if found else None)},
        )
        threshold = get_settings().intent_confidence_min
        fallback_usage = None
        if prediction.intent == "unclear" or prediction.confidence < threshold:
            fallback = _llm_intent_fallback(text, state)
            if fallback is not None:
                fallback_result, fallback_usage = fallback
                if fallback_result is not None and (
                    not complaint_signal or fallback_result.intent.value == "complaint"
                ):
                    fallback_result.reason = "GPT fallback after Jev was uncertain"
                    has_new_recommendation_slot = any((
                        current_slots.user_type is not None,
                        current_slots.budget_kind == BudgetKind.purchase,
                        current_slots.daily_km is not None,
                    ))
                    is_alternative = any(marker in normalize(text)["plain"] for marker in (
                        "mau khac", "xe khac", "ngoai", "khong phai", "tru", "them mau", "vai mau", "con mau nao", "con xe nao", "goi y them"
                    ))
                    if (
                        prior.get("_last_recommendation_reply")
                        and fallback_result.intent.value == "recommend_vehicle"
                        and not has_new_recommendation_slot
                        and not is_alternative
                        and route(text) is None
                    ):
                        fallback_result = IntentResult(
                            intent="recommend_vehicle", confidence=1,
                            reason="recommendation_reentry_choice", source="rule",
                        )
                        return {
                            "classification": fallback_result, "source": "rule",
                            "pre_mask": pre_mask, "model_calls_delta": 2,
                            "intent_fallback_usage": fallback_usage, "jev_attempted": True,
                        }
                    return {
                        "classification": fallback_result,
                        "source": ResultSource.llm.value,
                        "pre_mask": pre_mask,
                        "model_calls_delta": 2,
                        "intent_fallback_usage": fallback_usage,
                        "jev_attempted": True,
                    }
        if complaint_signal and (
            prediction.intent != "complaint" or prediction.confidence < threshold
        ):
            result = IntentResult(
                intent="unclear", confidence=prediction.confidence, reason="jev_pending:complaint_uncertain",
                missing=["intent"], source=CLASSIFIER.source,
            )
        elif prediction.intent == "unclear" and found is not None:
            result = found
        elif prediction.intent == "unclear":
            result = IntentResult(
                intent="unclear", confidence=prediction.confidence, reason="jev_pending:classifier_unclear",
                missing=["intent"], source=CLASSIFIER.source,
            )
        elif prediction.confidence < threshold:
            result = IntentResult(
                intent="unclear", confidence=prediction.confidence, reason="jev_pending:low_confidence",
                missing=["intent"], source=CLASSIFIER.source,
            )
        else:
            result = IntentResult(
                intent=prediction.intent, confidence=prediction.confidence,
                reason="validated intent prediction", source=CLASSIFIER.source,
            )
        if found is not None and result.intent == found.intent and not result.slots.model_dump(exclude_defaults=True):
            result.slots = found.slots
        has_new_recommendation_slot = any((
            current_slots.user_type is not None,
            current_slots.budget_kind == BudgetKind.purchase,
            current_slots.daily_km is not None,
        ))
        is_alternative = any(marker in normalize(text)["plain"] for marker in (
            "mau khac", "xe khac", "ngoai", "khong phai", "tru", "them mau", "vai mau", "con mau nao", "con xe nao", "goi y them"
        ))
        if (
            result.intent.value == "recommend_vehicle"
            and prior.get("_last_recommendation_reply")
            and not has_new_recommendation_slot
            and not is_alternative
            and route(text) is None
        ):
            result = IntentResult(
                intent="recommend_vehicle", confidence=1,
                reason="recommendation_reentry_choice", source="rule",
            )
            return {
                "classification": result, "source": "rule", "pre_mask": pre_mask,
                "model_calls_delta": int(
                    CLASSIFIER.source == ResultSource.jev
                    and not isinstance(CLASSIFIER, UnavailableIntentClassifier)
                ) + int(fallback_usage is not None),
                "intent_fallback_usage": fallback_usage,
                "jev_attempted": CLASSIFIER.source == ResultSource.jev
                and not isinstance(CLASSIFIER, UnavailableIntentClassifier),
            }
        logger.info(
            "classifier_call request_id=%s model=%s status=%s duration_ms=%.2f",
            current_request_id(), get_settings().typesafe_model_name,
            "accepted" if result.intent != "unclear" else "clarify",
            (time.perf_counter() - classifier_started) * 1000,
        )
        _emit_progress(
            state, "jev_classifier", "complete" if result.intent != "unclear" else "clarify",
            "Đã hiểu nội dung chị cần tư vấn."
            if result.intent != "unclear" else "Cần hỏi thêm để hiểu đúng yêu cầu.",
        )
        return {
            "classification": result, "source": getattr(CLASSIFIER.source, "value", CLASSIFIER.source),
            "model_calls_delta": int(
                CLASSIFIER.source == ResultSource.jev and not isinstance(CLASSIFIER, UnavailableIntentClassifier)
            ) + int(fallback_usage is not None),
            "intent_fallback_usage": fallback_usage,
            "jev_attempted": CLASSIFIER.source == ResultSource.jev
            and not isinstance(CLASSIFIER, UnavailableIntentClassifier),
        }
    except Exception as exc:
        logger.info(
            "classifier_call request_id=%s model=%s status=error error_type=%s duration_ms=%.2f",
            current_request_id(), get_settings().typesafe_model_name,
            type(exc).__name__,
            (time.perf_counter() - locals().get("classifier_started", time.perf_counter())) * 1000,
        )
        logger.warning("intent_classifier_failed error_type=%s", type(exc).__name__)
        _emit_progress(state, "jev_classifier", "error", "Đang kiểm tra lại để hiểu đúng yêu cầu…")
        fallback = _llm_intent_fallback(text, state)
        if fallback is not None:
            fallback_result, fallback_usage = fallback
            if fallback_result is not None and (
                not complaint_signal or fallback_result.intent.value == "complaint"
            ):
                fallback_result.reason = "GPT fallback after Jev failed"
                has_new_recommendation_slot = any((
                    current_slots.user_type is not None,
                    current_slots.budget_kind == BudgetKind.purchase,
                    current_slots.daily_km is not None,
                ))
                is_alternative = any(marker in normalize(text)["plain"] for marker in (
                    "mau khac", "xe khac", "ngoai", "khong phai", "tru", "them mau", "vai mau", "con mau nao", "con xe nao", "goi y them"
                ))
                if (
                    prior.get("_last_recommendation_reply")
                    and fallback_result.intent.value == "recommend_vehicle"
                    and not has_new_recommendation_slot
                    and not is_alternative
                    and route(text) is None
                ):
                    fallback_result = IntentResult(
                        intent="recommend_vehicle", confidence=1,
                        reason="recommendation_reentry_choice", source="rule",
                    )
                    return {
                        "classification": fallback_result, "source": "rule",
                        "pre_mask": pre_mask,
                        "model_calls_delta": 1 + int(
                            not isinstance(CLASSIFIER, UnavailableIntentClassifier)
                        ),
                        "intent_fallback_usage": fallback_usage,
                        "jev_attempted": not isinstance(CLASSIFIER, UnavailableIntentClassifier),
                    }
                return {
                    "classification": fallback_result,
                    "source": ResultSource.llm.value,
                    "pre_mask": pre_mask,
                    "model_calls_delta": 1 + int(
                        not isinstance(CLASSIFIER, UnavailableIntentClassifier)
                    ),
                    "intent_fallback_usage": fallback_usage,
                    "jev_attempted": not isinstance(CLASSIFIER, UnavailableIntentClassifier),
                }
        result = IntentResult(
            intent="unclear", confidence=0,
            reason="jev_pending:complaint_unavailable" if complaint_signal else "jev_pending:classifier_unavailable",
            missing=["intent"],
            source=CLASSIFIER.source,
        )
        if found is not None:
            result = found
        return {
            "classification": result, "source": getattr(CLASSIFIER.source, "value", CLASSIFIER.source),
            "model_calls_delta": int(
                CLASSIFIER.source == ResultSource.jev and not isinstance(CLASSIFIER, UnavailableIntentClassifier)
            ) + int(fallback is not None and fallback[1] is not None),
            "intent_fallback_usage": fallback[1] if fallback is not None else None,
            "jev_attempted": CLASSIFIER.source == ResultSource.jev
            and not isinstance(CLASSIFIER, UnavailableIntentClassifier),
        }


def _slots(state):
    result = state["classification"]
    prior = state.get("slots", {})
    if state.get("clear_recommendation_slots"):
        prior = {
            key: value for key, value in prior.items()
            if key in {"_last_recommendation_reply"}
        }
    pending = state.get("pending_clarification") or {}
    extracted = _resolve_pending_recommendation_budget(
        extract_slots(state["message"]), pending, state["message"]
    )
    resolved = confirm_pending_amount(prior, state["message"]) if prior.get("_amount_role_pending") else None
    if resolved is not None:
        extracted = resolved
    merged = merge_slots(prior, extracted)
    if result.slots.user_type is not None:
        merged = merged.model_copy(update={"user_type": result.slots.user_type})
    slots = dict(prior)
    for key, value in merged.model_dump(exclude_none=True).items():
        if value not in (None, [], {}):
            slots[key] = value.value if hasattr(value, "value") else value
    # Classifier/rule slots are used only for non-amount entities. Money and
    # distance values always come from the deterministic extractor.
    rule_slots = result.slots.model_dump(exclude_none=True)
    for key in ("model", "models", "location", "problem", "color", "preferences"):
        if rule_slots.get(key):
            slots[key] = rule_slots[key]
    current_excluded = list(prior.get("exclude_models") or [])
    if rule_slots.get("exclude_models"):
        for m in rule_slots["exclude_models"]:
            if m not in current_excluded:
                current_excluded.append(m)
        slots["exclude_models"] = current_excluded
    elif any(marker in normalize(state["message"])["plain"] for marker in ("mau khac", "xe khac", "them mau", "vai mau", "con mau nao")):
        previous_shown = state.get("last_models") or prior.get("models") or []
        for m in previous_shown:
            if m not in current_excluded:
                current_excluded.append(m)
        slots["exclude_models"] = current_excluded
    slots["user_type"] = merged.user_type.value if merged.user_type else None
    slots["budget_million"] = (
        merged.budget_million if merged.budget_kind == BudgetKind.purchase else None
    )
    slots["monthly_budget_million"] = (
        merged.budget_million if merged.budget_kind == BudgetKind.per_month else None
    )
    slots["budget_kind"] = merged.budget_kind.value if merged.budget_kind else None
    slots["daily_km"] = merged.daily_km
    slots["needs"] = [need.value for need in merged.needs]
    slots["amount_candidates"] = [candidate.model_dump(mode="json") for candidate in merged.amount_candidates]
    slots["amount_role"] = merged.amount_role.value
    slots["deposit_amount_million"] = merged.deposit_amount_million
    # An unresolved amount should block only the recommendation flow that asked
    # about it. A new topic must be answerable without being trapped by stale state.
    slots["_amount_role_pending"] = needs_amount_clarification(merged)
    slots["_mask"] = compute_mask(merged)
    if result.intent.value == "compare_with_gasoline" and not slots.get("model") and get_settings().best_selling_model:
        slots["model"] = get_settings().best_selling_model
        slots["default_model_used"] = True
    # New explicit values override session values; short pronouns use recent vehicle.
    if re.search(r"\b(cai do|no|mau den|mau do)\b", normalize(state["message"])["plain"]) and state["last_models"]:
        slots["model"] = state["last_models"][-1]
    slots["_last_intent"] = result.intent.value
    return {"slots": slots}


def _gate(state):
    r = state["classification"]
    slots = state["slots"]
    missing = list(r.missing)
    if r.reason == "recommendation_reentry_choice":
        return {"clarify": True, "missing": ["recommendation_reentry"], "mask": slots.get("_mask", 0)}
    if r.reason in {"recommendation_reentry_show", "recommendation_reentry_continue"}:
        return {"clarify": False, "missing": [], "mask": slots.get("_mask", 0)}
    if r.reason == "recommendation_reentry_new":
        return {"clarify": True, "missing": ["user_type"], "mask": 0}
    if r.reason.startswith("installment_policy:"):
        return {"clarify": False, "missing": [], "mask": slots.get("_mask", 0)}
    if r.reason.startswith("quick_menu:"):
        return {"clarify": False, "missing": [], "mask": slots.get("_mask", 0)}
    if r.reason.startswith("jev_pending:"):
        return {"clarify": True, "missing": ["intent"], "mask": slots.get("_mask", 0)}
    if r.intent.value == "recommend_vehicle" and slots.get("_amount_role_pending"):
        if (state.get("pending_clarification") or {}).get("ask_count", 0) >= 2:
            return {"clarify": False, "missing": [], "mask": slots.get("_mask", 0)}
        return {"clarify": True, "missing": ["amount_role"], "mask": slots.get("_mask", 0)}
    required = {
        "vehicle_info": [],
        "installment_info": ["model"],
        "find_showroom": ["location"],
        "compare_vehicles": ["models"],
        "compare_with_gasoline": ["model"],
        "recommend_vehicle": [],
    }
    raw_text = state.get("message", "")
    has_explicit_model_word = bool(re.search(r"\bmẫu\b", raw_text, re.I))
    has_explicit_color_word = bool(re.search(r"\b(màu|sắc|bảng màu|tông màu|màu sơn|color)\b", raw_text, re.I))
    is_color_topic = (
        r.intent == "vehicle_info"
        and not (has_explicit_model_word and not has_explicit_color_word)
        and (
            r.reason in ("general_colors", "color_preference")
            or bool(slots.get("color"))
            or has_explicit_color_word
            or any(
                marker in normalize(raw_text)["plain"]
                for marker in ("color", "bang mau", "mau sac", "mau gi")
            )
        )
    )
    is_overview_topic = r.intent == "vehicle_info" and (r.reason in ("catalog_overview", "general_range_inquiry") or (has_explicit_model_word and not has_explicit_color_word))
    raw_plain_text = normalize(raw_text)["plain"]
    is_rag_topic = r.reason in ("rag_safety", "general_range_inquiry") or any(
        w in raw_plain_text
        for w in (
            "chong chay", "chay no", "an toan pin", "an toan", "ngap nuoc", "loi nuoc", "chong nuoc",
            "sac qua dem", "bao quan pin", "qua nhiet", "boc khoi", "ip67", "co no", "co chay",
            "ro dien", "giat", "giat dien", "phat no", "chap dien", "mui khet",
            "di duoc bao lau", "di duoc bao xa", "bao lau thi het", "bao lau het pin"
        )
    )



    for key in required.get(r.intent, []):
        if r.intent == "vehicle_info" and (is_color_topic or is_overview_topic or is_rag_topic):
            continue
        if not slots.get(key):
            missing.append(key)

    if r.intent == "compare_vehicles" and len(slots.get("models", [])) < 2:
        missing.append("at least two vehicle models")
    if r.intent == "recommend_vehicle" and not slots.get("preferences"):
        plan = recommendation_plan(
            slots.get("_mask", 0), slots.get("budget_kind"),
            amount_role_unconfirmed=slots.get("_amount_role_pending", False),
        )
        if (state.get("pending_clarification") or {}).get("ask_count", 0) >= 2:
            plan = type(plan)(True, ())
        if not plan.execute_search:
            missing.extend(plan.ask_for[:1] or ["recommendation_slots"])
    return {
        "clarify": r.intent == "unclear" or bool(missing) or r.confidence < get_settings().intent_confidence_min,
        "missing": missing,
        "mask": slots.get("_mask", 0),
    }


def _clarification_text(state):
    result = state["classification"]
    slots = state.get("slots", {})
    if result.reason == "recommendation_reentry_choice":
        audience = {
            "HSSV": "học sinh/sinh viên",
            "SHIPPER": "shipper/giao hàng",
            "NGUOI_DI_LAM": "người đi làm",
        }.get(slots.get("user_type"), "")
        details = [value for value in (
            audience,
            f"ngân sách {slots['budget_million']:g} triệu" if slots.get("budget_million") is not None else None,
            f"quãng đường {slots['daily_km']:g} km/ngày" if slots.get("daily_km") is not None else None,
        ) if value]
        summary = ", ".join(details) or "nhu cầu bạn đã nêu"
        return (
            f"Trước đó mình đã tư vấn theo {summary}. "
            "Bạn muốn xem thêm các mẫu xe khác trong cùng tầm giá này, "
            "hay bạn muốn đặt lại nhu cầu (ngân sách / quãng đường mới)?"
        )
    if result.reason == "affirmative_model_exploration":
        color_pref = slots.get("color")
        color_note = f" màu {color_pref}" if color_pref else ""
        return (
            f"Dạ được chứ! Để mình tư vấn mẫu xe{color_note} phù hợp nhất, "
            "bạn cho mình biết ngân sách dự kiến hoặc quãng đường bạn đi mỗi ngày khoảng bao nhiêu nhé?"
        )
    if result.reason == "recommendation_reentry_new":
        return "Mình bắt đầu nhu cầu mới nhé. Xe dành cho ai: học sinh/sinh viên, người đi làm hay giao hàng?"
    if result.reason.startswith("quick_menu:"):
        return quick_menu_reply(result.reason.split(":", 1)[1])
    if result.reason.startswith("jev_pending:complaint"):
        return "Mình ghi nhận bạn đang phản ánh vấn đề. Bạn muốn báo lỗi xe để nhân viên hỗ trợ hay đang cần tư vấn nội dung khác?"
    if result.reason.startswith("jev_pending:"):
        return "Mình chưa xác định rõ yêu cầu. Bạn muốn tư vấn chọn xe, hỏi thông tin mẫu xe hay tìm showroom?"
    if result.reason == "slot_unclear:user_type":
        return (
            "Mình chưa xác định chắc nhóm đối tượng của bạn. Bạn thuộc nhóm học sinh/sinh viên "
            "(đi học, đến trường/đến lớp), người đi làm hay giao hàng?"
        )
    if result.intent.value == "recommend_vehicle" and slots.get("_amount_role_pending"):
        return clarification_for_plan(recommendation_plan(
            slots.get("_mask", 0), slots.get("budget_kind"), amount_role_unconfirmed=True
        ), user_type=slots.get("user_type"))
    if result.intent == "recommend_vehicle":
        plan = recommendation_plan(slots.get("_mask", 0), slots.get("budget_kind"))
        plan = type(plan)(False, plan.ask_for[:1])
        raw_msg_plain = normalize(state.get("message", ""))["plain"]
        has_installment_inquiry = "TRAGOP" in (slots.get("needs") or []) or any(
            w in raw_msg_plain for w in ("tra gop", "gop hang thang")
        )
        if has_installment_inquiry and plan.ask_for == ("budget",):
            question = "Bạn dự kiến ngân sách mua xe khoảng bao nhiêu triệu đồng (hoặc khả năng trả trước khoảng bao nhiêu) để mình gợi ý mẫu xe phù hợp nhé?"
        else:
            question = clarification_for_plan(plan, user_type=slots.get("user_type"))
        details = []
        audience = {
            "HSSV": "bạn là học sinh/sinh viên",
            "SHIPPER": "bạn làm giao hàng",
            "NGUOI_DI_LAM": "bạn đi làm",
        }.get(slots.get("user_type"))
        if audience:
            details.append(audience)
        if slots.get("daily_km") is not None:
            details.append(f"bạn đi khoảng {slots['daily_km']:g} km mỗi ngày")
        if slots.get("budget_kind") == "purchase" and slots.get("budget_million") is not None:
            details.append(f"ngân sách mua xe khoảng {slots['budget_million']:g} triệu đồng")

        installment_prefix = (
            "Dạ được chứ ạ! Bên mình có hỗ trợ mua xe trả góp qua các đối tác ngân hàng/công ty tài chính liên kết tại showroom. "
            if has_installment_inquiry
            else ""
        )
        if details and not plan.execute_search:
            return f"{installment_prefix}Mình đã ghi nhận: {', '.join(details)}. {question}"
        if installment_prefix and not plan.execute_search:
            return f"{installment_prefix}{question}"
        return question
    if result.intent == "unclear":
        return "Bạn muốn tư vấn chọn xe, hỏi thông tin mẫu xe hay tìm cửa hàng?"
    labels = {
        "model": "tên mẫu xe",
        "models": "ít nhất hai mẫu xe muốn so sánh",
        "location": "tỉnh/thành phố",
    }
    question = labels.get(state.get("missing", [""])[0], "thông tin còn thiếu")
    return f"Bạn cho mình biết {question} nhé?"


def _execute(state):
    r = state["classification"]
    s = state["slots"]
    result = {}
    used = []
    _emit_progress(state, "tools", "running", "Đang xử lý yêu cầu và tra cứu dữ liệu phù hợp…")

    def _validate_next_tool(name, **arguments):
        if len(used) >= get_settings().max_tool_steps:
            raise RuntimeError("max_tool_steps_reached")
        return _validate_tool(name, **arguments)

    def _finish_without_llm():
        _emit_progress(state, "tools", "complete", "Đã tra cứu thông tin phù hợp.")
        _emit_progress(state, "llm_executor", "skipped", "Đã có thông tin trả lời hoặc cần chị xác nhận thêm.")

    def _attach_flow_b_faq(tool_result):
        """Use Flow B's FAQ matcher as a topic hint while keeping Flow A evidence authoritative."""
        from app.agent.contracts import Answerability, QueryClass, RetrievalNeed, ScopeDecision, ScopeKind
        from app.agent.response.faq import match_faq

        faq = match_faq(
            state["message"],
            ScopeDecision(
                scope=ScopeKind.COMMON_DOMAIN,
                answerability=Answerability.ANSWERABLE,
                query_class=QueryClass.POLICY,
                retrieval_needs=[RetrievalNeed.POLICY],
                confidence=0.9,
            ),
        )
        if faq is not None:
            tool_result["faq_match"] = {
                "faq_id": faq.definition.faq_id,
                "template": faq.definition.template,
                "confidence": faq.confidence,
            }

    if r.reason == "recommendation_reentry_show":
        _finish_without_llm()
        return {
            "tool_results": {}, "used_tools": [],
            "reply": s.get("_last_recommendation_reply", "Mình chưa có gợi ý xe trước đó để hiển thị lại."),
            "verifier_pass": True, "executor_used": False,
        }

    if r.reason.startswith("quick_menu:"):
        _finish_without_llm()
        return {
            "tool_results": {}, "used_tools": [], "reply": quick_menu_reply(r.reason.split(":", 1)[1]),
            "verifier_pass": True, "executor_used": False,
        }
    if r.reason == "history recall":
        _finish_without_llm()
        earlier = next((x["content"] for x in state.get("history", []) if x.get("role") == "user"), None)
        return {
            "tool_results": {},
            "used_tools": [],
            "reply": f"Ở lượt đầu mình ghi nhận bạn nói: {earlier}"
            if earlier
            else "Mình chưa có lượt trước trong phiên này.",
            "verifier_pass": True,
        }
    # Classifier output can route a request, but it cannot alone authorize a
    # transactional/HITL side effect. The rule path handles explicit requests.
    if r.source in (ResultSource.jev, ResultSource.mock) and r.intent in (
        "installment_request", "deposit_request"
    ):
        _finish_without_llm()
        return {
            "tool_results": {}, "used_tools": [],
            "reply": "Mình hiểu bạn đang cân nhắc yêu cầu này. Bạn xác nhận muốn mình chuyển yêu cầu đến nhân viên hỗ trợ nhé?",
            "verifier_pass": True, "executor_used": False, "model_calls_delta": 0,
        }
    if r.intent == "recommend_vehicle":
        plan = recommendation_plan(s.get("_mask", 0), s.get("budget_kind"))
        pending_asks = (state.get("pending_clarification") or {}).get("ask_count", 0)
        if s.get("preferences") or pending_asks >= 2:
            plan = type(plan)(True, ())
        if not plan.execute_search and not s.get("preferences"):
            _finish_without_llm()
            return {
                "tool_results": {}, "used_tools": [], "reply": clarification_for_plan(plan, user_type=s.get("user_type")),
                "verifier_pass": True, "executor_used": False,
            }
        args = _validate_next_tool(
            "search_vehicles", user_type=s.get("user_type"),
            budget_million=s.get("budget_million") if s.get("budget_kind") == BudgetKind.purchase.value else None,
            daily_km=s.get("daily_km"),
            color=s.get("color"),
            exclude_models=s.get("exclude_models", []),
            preferences=s.get("preferences", []),
        )
        result["search_vehicles"] = _run_tool("search_vehicles", tools.search_vehicles,
            args.get("user_type"), args.get("budget_million"), args.get("daily_km"),
            exclude_models=args.get("exclude_models"),
            color=args.get("color"),
            preferences=args.get("preferences", []),
        )
        if isinstance(result.get("search_vehicles"), dict) and (r.reason or "").startswith("consultative_feedback:"):
            feedback_val = r.reason.split(":", 1)[1] if ":" in r.reason else "affirmative"
            last_rep = s.get("_last_recommendation_reply", "")
            if any(w in last_rep.lower() for w in ("sac", "tram sac", "sac tai nha", "noi hoc/lam", "sac pin")):
                fb_summary = (
                    "Khách hàng xác nhận CÓ chỗ sạc tại nhà hoặc nơi học/làm (rất thuận tiện sạc xe điện hàng ngày)."
                    if feedback_val == "affirmative"
                    else "Khách hàng xác nhận KHÔNG có chỗ sạc tại nhà/nơi làm (có thể cần sạc tại trạm sạc công cộng)."
                )
            else:
                fb_summary = (
                    f"Khách hàng phản hồi tích cực ({state['message']}) đối với câu hỏi gợi ý tư vấn trước đó."
                    if feedback_val == "affirmative"
                    else f"Khách hàng phản hồi ({state['message']}) chưa quan tâm hoặc từ chối gợi ý trước đó."
                )
            result["search_vehicles"]["customer_feedback"] = fb_summary
        used.append("search_vehicles")
    elif r.intent == "vehicle_info":
        has_msg_model = bool(re.search(r"\bmẫu\b", state.get("message", ""), re.I))
        has_msg_color = bool(re.search(r"\b(màu|sắc|bảng màu|tông màu|màu sơn|color)\b", state.get("message", ""), re.I))
        raw_plain = normalize(state["message"])["plain"]
        if r.reason == "cheapest_vehicles" or any(w in raw_plain for w in ("gia re", "re nhat", "thap nhat", "xe re", "tam gia re", "tiet kiem nhat", "gia thap")):
            args = _validate_next_tool("get_cheapest_vehicles")
            result["get_cheapest_vehicles"] = _run_tool("get_cheapest_vehicles", tools.get_cheapest_vehicles, **args)
            used.append("get_cheapest_vehicles")
        elif r.reason == "catalog_overview" or (has_msg_model and not has_msg_color and not s.get("model")):
            args = _validate_next_tool("get_catalog_overview")
            result["get_catalog_overview"] = _run_tool("get_catalog_overview", tools.get_catalog_overview, **args)
            used.append("get_catalog_overview")
        elif (r.reason in ("general_colors", "color_preference") or bool(s.get("color")) or has_msg_color) and not (has_msg_model and not has_msg_color):
            cq = s.get("color")
            if not cq:
                raw_plain = normalize(state["message"])["plain"]
                for col in ("do", "trang", "den", "xanh", "vang", "xam", "nau", "tim", "lavender"):
                    if re.search(r"\b" + col + r"\b", raw_plain):
                        cq = col
                        break
            args = _validate_next_tool("get_catalog_colors", color_query=cq)
            result["get_catalog_colors"] = _run_tool("get_catalog_colors", tools.get_catalog_colors, **args)
            used.append("get_catalog_colors")
        raw_plain = normalize(state["message"])["plain"]
        has_rag_safety = r.reason == "rag_safety" or any(
            w in raw_plain
            for w in (
                "chong chay", "chay no", "co no", "co chay", "chay", "boc khoi", "qua nhiet", "an toan",
                "ngap", "ngap nuoc", "nuoc", "loi nuoc", "chong nuoc", "troi mua", "ip67",
                "sac qua dem", "sac ngay", "vua chay",
                "bao quan", "khong dung lau", "de pin can",
                "bao hanh", "bao duong", "lich bao duong",
                "tu mo", "tu sua", "mui khet", "bat thuong", "su co",
                "ro dien", "giat", "giat dien", "phat no", "chap dien"
            )
        )
        if has_rag_safety:
            if any(w in raw_plain for w in ("chong chay", "chay no", "co no", "co chay", "chay", "boc khoi", "qua nhiet", "phat no", "an toan")):
                inquiry_focus = "fire_safety"
            elif any(w in raw_plain for w in ("ro dien", "giat", "giat dien", "chap dien")):
                inquiry_focus = "electrical_safety"
            elif any(w in raw_plain for w in ("ngap", "ngap nuoc", "nuoc", "loi nuoc", "chong nuoc", "troi mua", "ip67")):
                inquiry_focus = "water_safety"
            elif any(w in raw_plain for w in ("sac qua dem", "sac ngay", "vua chay")):
                inquiry_focus = "charging_safety"
            elif any(w in raw_plain for w in ("bao quan", "khong dung lau", "de pin can")):
                inquiry_focus = "battery_storage"
            else:
                inquiry_focus = "safety"

            rag_args = _validate_next_tool("search_policy_rag", query=state["message"], vehicle_id=s.get("model"))
            result["search_policy_rag"] = _run_tool("search_policy_rag", tools.search_policy_rag, **rag_args)
            result["search_policy_rag"]["inquiry_focus"] = inquiry_focus
            _attach_flow_b_faq(result["search_policy_rag"])
            if inquiry_focus == "water_safety" and "cm" in raw_plain and any(
                marker in raw_plain for marker in ("bao nhieu", "toi da", "do sau")
            ):
                result["search_policy_rag"]["unavailable_requested_fact"] = "safe_water_depth_cm"
            used.append("search_policy_rag")
            if s.get("model"):
                args = _validate_next_tool("get_vehicle", model=s["model"])
                result["get_vehicle"] = _run_tool("get_vehicle", tools.get_vehicle, args["model"])
                result["get_vehicle"]["user_type"] = s.get("user_type")
                result["get_vehicle"]["inquiry_focus"] = inquiry_focus
                used.append("get_vehicle")
        elif not s.get("model") and "get_cheapest_vehicles" not in result and "get_catalog_colors" not in result:
            if "get_catalog_overview" not in result:
                args = _validate_next_tool("get_catalog_overview")
                result["get_catalog_overview"] = _run_tool("get_catalog_overview", tools.get_catalog_overview, **args)
                used.append("get_catalog_overview")
            if "search_policy_rag" not in result:
                rag_args = _validate_next_tool("search_policy_rag", query=state["message"])
                result["search_policy_rag"] = _run_tool("search_policy_rag", tools.search_policy_rag, **rag_args)
                used.append("search_policy_rag")
            is_battery_types = any(w in raw_plain for w in ("may loai", "cac loai", "loai pin", "nhung loai", "cong nghe pin", "kieu pin", "loai nao", "phan loai"))
            is_battery_range = any(w in raw_plain for w in ("bao lau", "bao xa", "het pin", "tam chay", "may tieng", "di duoc bao", "thoi gian su dung", "su dung pin")) and not is_battery_types
            if is_battery_types:
                result["get_catalog_overview"]["inquiry_focus"] = "battery_types"
            elif is_battery_range:
                result["get_catalog_overview"]["inquiry_focus"] = "battery_range_and_endurance"

        elif s.get("model"):
            args = _validate_next_tool("get_vehicle", model=s["model"])
            result["get_vehicle"] = _run_tool("get_vehicle", tools.get_vehicle, args["model"])
            result["get_vehicle"]["user_type"] = s.get("user_type")
            if any(w in raw_plain for w in ("gia", "bao nhieu", "gia ca", "tien", "gia nhieu", "bao nhieu tien")):
                inquiry_focus = "price"
            elif any(w in raw_plain for w in ("quang duong", "tam chay", "di duoc bao xa", "di xa", "km")):
                inquiry_focus = "range"
            elif any(w in raw_plain for w in ("van toc", "toc do", "chay nhanh", "toc do toi da")):
                inquiry_focus = "speed"
            else:
                inquiry_focus = "general"
            result["get_vehicle"]["inquiry_focus"] = inquiry_focus
            used.append("get_vehicle")
    elif r.intent == "compare_vehicles":
        args = _validate_next_tool("compare_vehicles", models=s["models"])
        result["compare_vehicles"] = _run_tool("compare_vehicles", tools.compare_vehicles, args["models"])
        used.append("compare_vehicles")
    elif r.intent == "battery_policy":
        rag_args = _validate_next_tool("search_policy_rag", query=state["message"], vehicle_id=s.get("model"))
        result["search_policy_rag"] = _run_tool("search_policy_rag", tools.search_policy_rag, **rag_args)
        _attach_flow_b_faq(result["search_policy_rag"])
        used.append("search_policy_rag")
        args = _validate_next_tool("get_battery_policy", model=s.get("model"))
        result["get_battery_policy"] = _run_tool("get_battery_policy", tools.get_battery_policy, args.get("model"))
        used.append("get_battery_policy")
        if not s.get("model"):
            args_overview = _validate_next_tool("get_catalog_overview")
            result["get_catalog_overview"] = _run_tool("get_catalog_overview", tools.get_catalog_overview, **args_overview)
            used.append("get_catalog_overview")

    elif r.intent in ("installment_info", "installment_request"):
        if s.get("model") and not r.reason.startswith("installment_policy:"):
            args = _validate_next_tool("estimate_installment", model=s["model"])
            result["estimate_installment"] = _run_tool("estimate_installment", tools.estimate_installment, args["model"])
            used.append("estimate_installment")
    elif r.intent == "compare_with_gasoline":
        cfg = get_settings()
        args = _validate_next_tool("compare_with_gasoline", model=s["model"])
        result["compare_with_gasoline"] = _run_tool(
            "compare_with_gasoline", tools.compare_with_gasoline, args["model"], cfg.gasoline_compare_km_per_month
        )
        used.append("compare_with_gasoline")
    elif r.intent == "find_showroom":
        loc_val = s.get("location")
        args = _validate_next_tool("find_showrooms", location=loc_val) if loc_val else {"location": None}
        result["find_showrooms"] = _run_tool("find_showrooms", tools.find_showrooms, args.get("location"))
        used.append("find_showrooms")
    elif r.intent == "installment_request":
        pass
    elif r.intent == "deposit_request":
        pass
    elif r.intent == "complaint":
        pass
    if r.intent in ("installment_request", "deposit_request"):
        handoff_summary = "Customer requests staff assistance with installment registration." if r.intent == "installment_request" else "Customer requests staff assistance with a deposit request."
        if s.get("model"):
            handoff_summary += f" Model: {s['model']}."
        args = _validate_next_tool(
            "handoff_to_human", reason=r.intent, summary=handoff_summary, intent=r.intent,
            session_id=state["session_id"], model=s.get("model"),
        )
        item = _run_tool("handoff_to_human", handoff_to_human,
            QUEUE, args["reason"], args["summary"], args["intent"], args["session_id"], args.get("model")
        )
        result["handoff"] = item
        used.append("handoff_to_human")
    if r.intent == "complaint":
        handoff_summary = "Customer reports a vehicle issue and requests staff assistance."
        if s.get("model"):
            handoff_summary += f" Model: {s['model']}."
        args = _validate_next_tool(
            "create_complaint_ticket", model=s.get("model"),
            problem="Vehicle issue reported", summary=handoff_summary,
            session_id=state["session_id"],
        )
        item = _run_tool("create_complaint_ticket", create_complaint_ticket,
            QUEUE, args.get("model"), args["problem"], args["summary"], args["session_id"]
        )
        result["handoff"] = item
        used.append("create_complaint_ticket")
    if "official support" in (r.reason or "").lower() and len(used) < get_settings().max_tool_steps:
        args = _validate_next_tool(
            "handoff_to_human", reason="official_support_required", summary=state["message"],
            intent=r.intent.value, session_id=state["session_id"], model=s.get("model"),
        )
        item = _run_tool("handoff_to_human", handoff_to_human,
            QUEUE, args["reason"], args["summary"], args["intent"], args["session_id"], args.get("model")
        )
        result["handoff"] = item
        used.append("handoff_to_human")
    _emit_progress(state, "tools", "complete", "Đã tra cứu thông tin phù hợp.")
    english = is_english(state["message"])
    draft = reply_in_english(r, result, s) if english else reply_for(r, result, s)
    if r.intent == "recommend_vehicle" and plan.ask_for:
        follow_up = clarification_for_plan(type(plan)(False, plan.ask_for[:1]), user_type=s.get("user_type"))
        if follow_up and follow_up not in draft:
            draft = f"{draft}\n\n{follow_up}"
    if r.intent == "recommend_vehicle" and pending_asks >= 2:
        assumed_missing = [
            label for key, label, present in (
                ("budget", "ngân sách mua xe", s.get("budget_kind") == BudgetKind.purchase.value),
                ("daily_km", "quãng đường mỗi ngày", s.get("daily_km") is not None),
                ("user_type", "mục đích sử dụng", bool(s.get("user_type"))),
            ) if not present
        ]
        if assumed_missing:
            draft = (
                f"Mình tạm giả định chưa có thông tin về {', '.join(assumed_missing)}; "
                f"dưới đây là vài mẫu để bạn tham khảo.\n\n{draft}"
            )
    executor_usage = {"input_tokens": 0, "output_tokens": 0}
    executor_used = False
    has_ambiguous_lookup = any(
        isinstance(value, dict) and value.get("ambiguous")
        for value in result.values()
    )
    has_deterministic_calculation = any(
        key in result
        for key in ("estimate_installment", "compare_with_gasoline", "estimate_ownership_cost")
    )
    if (
        state.get("total_model_calls", 0) + int(state.get("model_calls_delta", 0)) < get_settings().max_model_calls_per_conversation
        and bool(get_settings().openai_api_key.strip())
        and r.intent.value in ("recommend_vehicle", "vehicle_info", "compare_vehicles", "compare_with_gasoline", "battery_policy", "installment_info", "find_showroom")
        and result
        and not has_ambiguous_lookup
        and not has_deterministic_calculation
    ):
        _emit_progress(
            state, "llm_executor", "running",
            "Đang soạn câu trả lời dựa trên thông tin đã tra cứu…",
        )
        executor_started = time.perf_counter()
        try:
            executor_evidence = result
            if r.intent.value == "recommend_vehicle":
                criteria = {
                    key: s.get(key)
                    for key in (
                        "user_type", "budget_kind", "budget_million",
                        "monthly_budget_million", "daily_km", "needs",
                    )
                    if s.get(key) not in (None, [], "")
                }
                if criteria:
                    executor_evidence = {**result, "customer_provided_criteria": criteria}
            elif r.intent.value == "battery_policy":
                user_msg = state.get("message", "")
                user_plain = normalize(user_msg)["plain"]
                is_swap = any(k in user_plain for k in ("doi pin", "doi tra pin", "tra pin", "doi tra"))
                is_rental = "thue pin" in user_plain
                executor_evidence = {
                    **result,
                    "inquiry_focus": "battery_swap" if is_swap and not is_rental else ("battery_rental" if is_rental and not is_swap else "general"),
                }
            executor_evidence = {
                **executor_evidence,
                "original_user_message": state.get("message", ""),
                "preferences": s.get("preferences", []),
            }
            generated, executor_usage = phrase(r.intent.value, "en" if english else "vi", executor_evidence)
            if generated:
                draft = generated
                executor_used = True
            logger.info(
                "executor_call request_id=%s model=%s status=%s duration_ms=%.2f",
                current_request_id(), get_settings().executor_model, "success" if generated else "empty",
                (time.perf_counter() - executor_started) * 1000,
            )
            _emit_progress(
                state, "llm_executor", "complete" if generated else "skipped",
                "Đã soạn câu trả lời." if generated else "Chưa có đủ thông tin để trả lời đầy đủ.",
            )
        except Exception as exc:
            logger.warning("executor_unavailable request_id=%s intent=%s error_type=provider_error exc=%s", current_request_id(), r.intent.value, exc)
            _emit_progress(state, "llm_executor", "error", "Tư vấn tạm thời bị gián đoạn; đang kiểm tra thông tin có thể trả lời.")
    else:
        _emit_progress(state, "llm_executor", "skipped", "Đang trả lời theo thông tin đã đối chiếu.")
    verification_evidence = result
    if r.intent == "recommend_vehicle":
        # Customer-provided criteria may be repeated in the contextual intro;
        # keep them explicit for verification without weakening catalog checks.
        verification_evidence = {
            **result,
            "customer_provided_criteria": {
                key: s.get(key)
                for key in (
                    "user_type", "budget_kind", "budget_million",
                    "monthly_budget_million", "daily_km", "needs",
                )
                if s.get(key) not in (None, [], "")
            },
        }
    ok, failures = _safe_verify(draft, verification_evidence)
    retry_count = 0
    if not ok and executor_used and get_settings().llm_max_retries > 0:
        _emit_progress(state, "llm_executor", "running", "Đang kiểm tra lại câu trả lời…")
        try:
            retry_count = 1
            repaired, retry_usage = phrase(r.intent.value, "en" if english else "vi", verification_evidence, repair=True)
            executor_usage = {
                "input_tokens": (
                    executor_usage.get("input_tokens") + retry_usage.get("input_tokens")
                    if executor_usage.get("input_tokens") is not None and retry_usage.get("input_tokens") is not None
                    else None
                ),
                "output_tokens": (
                    executor_usage.get("output_tokens") + retry_usage.get("output_tokens")
                    if executor_usage.get("output_tokens") is not None and retry_usage.get("output_tokens") is not None
                    else None
                ),
            }
            if repaired:
                draft = repaired
        except Exception:
            logger.warning("executor_retry_unavailable intent=%s", r.intent.value)
        ok, failures = _safe_verify(draft, verification_evidence)
    if not ok:
        logger.warning("verifier_fail request_id=%s intent=%s violation_count=%s", current_request_id(), r.intent, len(failures))
        # Safe template contains only sourced facts or a no-data response.
        draft = "Chưa thể xác nhận các thông tin này từ danh mục xe. Tôi có thể chuyển nhân viên hỗ trợ."
        # A verifier failure must never leak an unchecked business-specific draft.
    if retry_count:
        _emit_progress(state, "llm_executor", "complete", "Đã kiểm tra xong câu trả lời.")
    return {
        "tool_results": result,
        "used_tools": used + (["executor_model"] if executor_used else []),
        "reply": draft,
        "verifier_pass": ok,
        "executor_usage": executor_usage,
        "executor_used": executor_used,
        "mask": s.get("_mask", 0),
        "retry_count": retry_count,
        "tool_steps": len(used),
    }


def _end(state):
    return {}


def _graph():
    g = StateGraph(GraphState)
    g.add_node("normalize", lambda s: {"normalized": normalize(s["message"])})

    def route_with_progress(state):
        _emit_progress(state, "rule_based", "running", "Đang đọc câu hỏi và nội dung trao đổi…")
        result = _intent(state)
        classification = result.get("classification")
        if result.get("source") == "rule" and classification:
            intent = classification.intent.value if hasattr(classification.intent, "value") else classification.intent
            _emit_progress(state, "rule_based", "complete", "Đã hiểu nội dung chị cần tư vấn.")
        return result

    def gate_with_progress(state):
        result = _gate(state)
        if result.get("clarify"):
            _emit_progress(state, "llm_executor", "skipped", "Cần chị cung cấp thêm thông tin trước khi tư vấn.")
        return result

    g.add_node("rule_router", route_with_progress)
    g.add_node("memory", _slots)
    g.add_node("gate", gate_with_progress)
    g.add_node(
        "ask_clarify",
        lambda s: {"reply": _clarification_text(s), "used_tools": []},
    )
    g.add_node("executor", _execute)
    g.set_entry_point("normalize")
    g.add_edge("normalize", "rule_router")
    g.add_edge("rule_router", "memory")
    g.add_edge("memory", "gate")
    g.add_conditional_edges(
        "gate",
        lambda s: "ask_clarify" if s["clarify"] else "executor",
        {"ask_clarify": "ask_clarify", "executor": "executor"},
    )
    g.add_edge("ask_clarify", END)
    g.add_edge("executor", END)
    return g.compile()


GRAPH = _graph()


@traced("advisor.turn")
async def process(session_id: str, message: str, state: dict | None = None, progress_callback=None):
    start = time.perf_counter()
    from app.nlu.schema import ChatRequest

    ChatRequest.model_validate({"session_id": session_id, "message": message})
    if len(message) > get_settings().max_message_chars:
        raise ValueError("message_exceeds_configured_limit")
    old = ConversationState.model_validate({"session_id": session_id, **(state or {})})
    runtime = old.runtime or ("legacy" if old.history else get_settings().agent_runtime)
    if runtime == "native":
        from app.agent.tool_calling.runtime import run_turn

        return await run_turn(old, message, progress_callback=progress_callback)
    initial = {
        "session_id": session_id,
        "message": message,
        "slots": old.slots,
        "last_models": old.last_models,
        "history": old.history,
        "pending_clarification": old.pending_clarification,
        "total_cost_usd": old.total_cost_usd,
        "total_model_calls": old.total_model_calls,
        "progress_callback": progress_callback,
    }
    result = GRAPH.invoke(initial)
    r = result["classification"]
    slots = result.get("slots", old.slots)
    tool_results = result.get("tool_results", {})
    models = r.slots.models or ([r.slots.model] if r.slots.model else [])
    if not models:
        models = [item.get("name") for item in tool_results.get("search_vehicles", {}).get("vehicles", []) if item.get("name")]
    if not models:
        models = old.last_models
    history = (old.history + [{"role": "user", "content": message}, {"role": "assistant", "content": result["reply"]}])[
        -get_settings().max_history_turns * 2 :
    ]
    executor_usage = result.get("executor_usage", {})
    cfg = get_settings()
    llm_calls = []
    classifier_called = result.get("model_calls_delta", 0) > 0
    slot_classification = result.get("slot_classification")
    fallback_usage = result.get("intent_fallback_usage")
    jev_attempted = result.get("jev_attempted", False) or (
        classifier_called and r.source == ResultSource.jev and not slot_classification
    )
    if jev_attempted or slot_classification:
        llm_calls.append(
            {
                "model": cfg.typesafe_model_name,
                "stage": "slot_classifier" if slot_classification else "intent_classifier",
                "input_tokens": None,
                "output_tokens": None,
                "cost_usd": None,
            }
        )
    if fallback_usage is not None:
        fallback_tokens_available = (
            fallback_usage.get("input_tokens") is not None
            and fallback_usage.get("output_tokens") is not None
        )
        fallback_rates_available = (
            cfg.intent_input_cost_per_million is not None
            and cfg.intent_output_cost_per_million is not None
        )
        fallback_cost = (
            (
                fallback_usage["input_tokens"] * cfg.intent_input_cost_per_million
                + fallback_usage["output_tokens"] * cfg.intent_output_cost_per_million
            ) / 1_000_000
            if fallback_tokens_available and fallback_rates_available
            else None
        )
        llm_calls.append(
            {
                "model": cfg.intent_model,
                "stage": "intent_fallback",
                "input_tokens": fallback_usage.get("input_tokens"),
                "output_tokens": fallback_usage.get("output_tokens"),
                "cost_usd": fallback_cost,
            }
        )
    if result.get("executor_used"):
        intent_rate_available = cfg.executor_input_cost_per_million not in (None, 0) and cfg.executor_output_cost_per_million not in (None, 0)
        executor_tokens_available = executor_usage.get("input_tokens") is not None and executor_usage.get("output_tokens") is not None
        executor_cost = (
            (executor_usage["input_tokens"] * cfg.executor_input_cost_per_million
             + executor_usage["output_tokens"] * cfg.executor_output_cost_per_million) / 1_000_000
            if intent_rate_available and executor_tokens_available else None
        )
        llm_calls.append(
            {
                "model": cfg.executor_model,
                "stage": "response_generation",
                "input_tokens": executor_usage.get("input_tokens"),
                "output_tokens": executor_usage.get("output_tokens"),
                "cost_usd": executor_cost,
            }
        )
    cost = None if any(call["cost_usd"] is None for call in llm_calls) else sum(call["cost_usd"] for call in llm_calls)
    recommendations = []
    if r.intent.value == "recommend_vehicle":
        search_result = tool_results.get("search_vehicles", {})
        for vehicle in search_result.get("vehicles", []):
            vehicle_id = (vehicle.get("source") or {}).get("id")
            if not vehicle_id:
                continue
            reasons = []
            if slots.get("budget_million") is not None:
                reasons.append(
                    "Mẫu xe có giá khởi điểm tốt nhất trong danh mục xe, gần nhất với ngân sách của bạn."
                    if search_result.get("budget_below_min_catalog")
                    else "Trong ngân sách đã nới 20% theo thông tin xe đã xác minh."
                    if search_result.get("budget_relaxed_20_percent")
                    else "Nằm trong ngân sách bạn đưa ra theo thông tin xe đã xác minh."
                )
            if slots.get("daily_km") is not None and vehicle.get("range_km") is not None:
                reasons.append("Tầm chạy theo thông tin xe đã xác minh đáp ứng quãng đường dự kiến mỗi ngày.")
            recommendations.append({"vehicle_id": vehicle_id, "reasons": reasons})
        if result.get("used_tools") and "search_vehicles" in result.get("used_tools", []):
            slots["_last_recommendation_reply"] = result["reply"]
    elif "get_cheapest_vehicles" in tool_results:
        cheap_data = tool_results.get("get_cheapest_vehicles") or {}
        for v in cheap_data.get("vehicles", [])[:4]:
            if v.get("vehicle_id"):
                p_text = f"{v.get('price_vnd'):,} VND" if v.get("price_vnd") else "11.600.000 VND"
                r_text = f"tầm hoạt động {v.get('range_km')} km" if v.get("range_km") else ""
                recommendations.append({
                    "vehicle_id": v["vehicle_id"],
                    "reasons": [f"Dòng xe có giá khởi điểm tiết kiệm nhất danh mục xe ({p_text}, {r_text})."]
                })
    elif "get_catalog_overview" in tool_results:
        rep_models = [
            ("vinfast-amio", "Dòng xe học sinh - sinh viên, nhỏ gọn, không cần bằng lái."),
            ("vinfast-feliz-2025", "Dòng xe phổ thông gia đình, cân bằng chi phí và cốp rộng."),
            ("vinfast-evo-grand", "Dòng xe cao cấp đi xa, tầm hoạt động vượt trội."),
            ("vinfast-zgoo", "Dòng xe đô thị nhỏ gọn, giá thành tiết kiệm."),
        ]
        for vid, reason in rep_models:
            recommendations.append({"vehicle_id": vid, "reasons": [reason]})
    elif "get_catalog_colors" in tool_results:
        colors_data = tool_results.get("get_catalog_colors") or {}
        matching_models = colors_data.get("matching_models") or []
        for m in matching_models[:4]:
            row, _ = tools.match(m)
            if row and row.get("vehicle_id"):
                recommendations.append({
                    "vehicle_id": row["vehicle_id"],
                    "reasons": ["Có tùy chọn màu sắc phù hợp sở thích của bạn."]
                })
    missing = result.get("missing", [])
    pending_clarification = (
        {
            "intent": "recommendation_reentry"
            if r.reason == "recommendation_reentry_choice"
            else r.intent.value,
            "missing": list(dict.fromkeys(missing)),
            "ask_count": (old.pending_clarification or {}).get("ask_count", 0) + 1,
        }
        if result.get("clarify") and missing
        else None
        if r.reason in {"recommendation_reentry_show", "recommendation_reentry_continue"}
        else old.pending_clarification
        if old.pending_clarification and old.pending_clarification.get("intent") != r.intent.value
        else None
    )
    new = ConversationState(
        session_id=session_id,
        runtime="legacy",
        slots=slots,
        last_models=models,
        history=history,
        pending_clarification=pending_clarification,
        pending_handoff=(tool_results.get("handoff", {}) or {}).get("id"),
        total_cost_usd=old.total_cost_usd + (cost or 0),
        total_model_calls=old.total_model_calls + result.get("model_calls_delta", 0) + int(bool(result.get("executor_used"))) + int(result.get("retry_count", 0)),
    )
    path = (
        "jev_ask" if r.reason.startswith("jev_pending:") or (r.source in (ResultSource.jev, ResultSource.mock) and not result.get("executor_used"))
        else "llm" if result.get("executor_used") or fallback_usage is not None else "rule"
    )
    logger.info(
        "pipeline_complete request_id=%s path=%s intent=%s model_calls=%s tool_steps=%s verifier_pass=%s",
        current_request_id(), path, r.intent.value,
        int(classifier_called) + int(bool(result.get("executor_used"))) + int(result.get("retry_count", 0)),
        result.get("tool_steps", 0), result.get("verifier_pass", True),
    )
    return {
        "reply": result["reply"],
        "intent": r.intent.value,
        "source": r.source,
        "path": path,
        "mask": slots.get("_mask", 0),
        "needs_handoff": bool(new.pending_handoff),
        "ticket_id": new.pending_handoff,
        "used_tools": result.get("used_tools", []),
        "sources": _collect_sources(tool_results),
        "recommendations": recommendations,
        "cost_usd": cost,
        "input_tokens": None if classifier_called else executor_usage.get("input_tokens"),
        "output_tokens": None if classifier_called else executor_usage.get("output_tokens"),
        "model": cfg.executor_model
        if result.get("executor_used")
        else (
            cfg.typesafe_model_name if slot_classification or r.source == ResultSource.jev
            else cfg.intent_model if r.source == "llm"
            else "classifier/mock" if r.source == ResultSource.mock
            else "rule/template"
        ),
        "llm_calls": llm_calls,
        "model_calls": len(llm_calls),
        "model_call_count": int(classifier_called) + int(bool(result.get("executor_used"))) + int(result.get("retry_count", 0)),
        "model_calls_total": new.total_model_calls,
        "tool_steps": result.get("tool_steps", len(result.get("used_tools", []))),
        "retry_count": result.get("retry_count", 0),
        "clarify": result.get("clarify", False),
        "latency_ms": round((time.perf_counter() - start) * 1000, 2),
        "verifier_pass": result.get("verifier_pass", True),
    }, new.model_dump()
