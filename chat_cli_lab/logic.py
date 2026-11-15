"""Standalone, evidence-bound chat flow over the read-only P-148 catalog."""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
import sqlite3
from copy import deepcopy

from data_source import DataSource, fold
from composition import validate_grounded, canonical_reference
from contract import ContractError
from faq_hit import conditions_for
from parse import normalized, parse_message
from offline_rules import classify_offline
from planner import frame_labels, validate_planner_frame, requested_topics
from providers import JevIntentClient, ProviderError, WriterClient
from storage import FAQStore
from clarification import make_pending, resume, MAX_ATTEMPTS
from executor import EvidenceExecutor
from budget import purchase_ceiling, ceiling_conditions
from installment import advise as installment_advice
from grounded_writer import writer_request, parse_proposal
from public_faq import save_public
from session_turns import session_kind
from session_context import budget_followup, next_step_request, explanation_followup
from evidence_review import review_request, validate_review, related_items
from feedback import validate_feedback, confirms_answer
from tool_answers import inputs_for, validate_requests, execute as execute_tool, answer_parts as tool_parts, projection


def vehicle_domain_signal(message: str, slots: dict) -> bool:
    """A visible vehicle term prevents an intent hint from refusing too early."""
    q = slots.get('normalized_message') or normalized(message)
    return bool(slots.get('explicit_vehicles') or slots.get('feature') or
                slots.get('attribute') or re.search(r'\b(?:xe|vinfast|phanh)\b', q))


# Facets describe what can change each answer. Values come from the query frame
# and catalog, never from a product-specific rule or a golden test example.
FAQ_FACETS = {
    "price": ("vehicles", "price_type", "location", "quoted_amount_vnd",
              "ask_battery_inclusion", "price_context", "budget_comparison"),
    "range": ("vehicles", "battery_count"),
    "charging": ("vehicles", "charge_type", "charge_method", "duration_limit_hours"),
    "feature": ("vehicles", "feature", "negated_feature", "wording"),
    "spec": ("vehicles", "attribute"),
    "safety": ("vehicles", "wording"),
    "policy": ("vehicles", "policy_topic", "battery_count", "wording"),
    "other": ("vehicles", "wording"),
    "recommendation": ("wording",),
    "overview": ("vehicles",),
    "comparison": ("vehicles",),
    "variants": ("vehicles",),
}


def key_for(intent: str, parsed: dict, message: str) -> str:
    vehicles = parsed.get("vehicles")
    if vehicles is None:
        vehicles = [parsed["vehicle_id"]] if parsed.get("vehicle_id") else []
    values = {"vehicles": vehicles, "price_type": parsed.get("price_type"),
              "location": parsed.get("location"),
              "quoted_amount_vnd": parsed.get("quoted_amount_vnd"),
              "ask_battery_inclusion": parsed.get("ask_battery_inclusion"),
              "price_context": parsed.get("price_context"),
              "budget_comparison": parsed.get("budget_vnd") is not None,
              "battery_count": parsed.get("battery_count"),
              "charge_type": parsed.get("charge_type"),
              "charge_method": parsed.get("charge_method"),
              "duration_limit_hours": parsed.get("duration_limit_hours"),
              "feature": parsed.get("feature"),
              "attribute": parsed.get("attribute"),
              "policy_topic": parsed.get("policy_topic"),
              "negated_feature": parsed.get("negated_feature"),
              "wording": re.sub(r"\s+", " ", normalized(message)).strip(" ?!.")}
    fields = {name: values[name] for name in FAQ_FACETS.get(intent, FAQ_FACETS["other"])}
    fields.update({"schema": 2, "intent": intent})
    return hashlib.sha256(json.dumps(fields, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def canonical(intent: str, vehicle_name: str | None, message: str, parsed: dict) -> str:
    name = vehicle_name or "mẫu xe được nhắc tới"
    location = f" tại {parsed['location']}" if parsed.get("location") else ""
    price_label = ("chưa gồm pin" if parsed.get("price_type") == "vehicle_without_battery"
                   else "gồm pin")
    count = parsed.get("battery_count")
    charge_label = "sạc nhanh" if parsed.get("charge_type") == "fast" else "sạc tiêu chuẩn"
    fixed = {"price": f"Giá mua {price_label} của {name}{location} là bao nhiêu?",
             "range": f"Tầm hoạt động công bố của {name}{f' với {count} pin' if count is not None else ''} là bao nhiêu?",
             "charging": f"Thời gian {charge_label} của {name} là bao lâu?",
             "recommendation": "Nên gợi ý xe nào theo nhu cầu và ngân sách hiện có?"}
    if intent == "overview":
        return f"Thông tin tổng quan đã xác minh về {name} là gì?"
    if intent == "comparison":
        return f"{name} giống và khác nhau thế nào theo thông số đã xác minh?"
    if intent == "variants":
        return f"Data v4 có những mẫu xe nào mang tên {name}?"
    return fixed.get(intent, re.sub(r"\s+", " ", message).strip()[:250])


def render(items: list[dict]) -> tuple[str, list[dict]]:
    citations: list[dict] = []
    index: dict[str, int] = {}
    lines = []
    for item in items:
        refs = []
        for source in item.get("sources", []):
            source_id = source["source_id"]
            if source_id not in index:
                index[source_id] = len(citations) + 1
                citations.append({"number": index[source_id], **source})
            ref = f"[{index[source_id]}]"
            if ref not in refs:
                refs.append(ref)
        lines.append(item["text"] + (" " + "".join(refs) if refs else ""))
    return "\n".join(lines), citations


from offline_runtime import OfflineRuntime
from catalog_presentation import present_catalog
from source_answers import (evidence_pool, select as select_sources,
                            answer_items as source_items,
                            source_fallback_items)
from verified_cache import save_answer


class ChatLab(OfflineRuntime):
    def __init__(self, data: DataSource, store: FAQStore, mode: str = "offline",
                 jev=None, writer: WriterClient | None = None,
                 tools_enabled: bool = True, social_faq=None,
                 intent_jev: JevIntentClient | None = None):
        if mode not in {"offline", "live"}:
            raise ValueError("mode must be offline or live")
        if mode == "live" and writer is None:
            raise ValueError("Live mode needs a writer client")
        self.data, self.store, self.mode = data, store, mode
        # The positional Jev slot is accepted for existing callers but is never used for FAQ selection.
        self.writer = writer
        self.intent_jev = intent_jev
        self.tools_enabled = bool(tools_enabled)
        self.social_faq = social_faq
        self.reset()

    def reset(self):
        self.purchase_method = None
        self.pending: dict | None = None
        self._pending_followup = False
        self.current_vehicle: str | None = None
        self.current_vehicles: list[str] = []
        self.profile = {"budget_vnd": None, "monthly_income_vnd": None,
                        "down_payment_vnd": None, "monthly_payment_limit_vnd": None,
                        "daily_km": None, "term_months": None,
                        "student": None, "university_student": None,
                        "age_years": None,
                        "delivery_rider": None}
        self.price_sensitive = False
        self.last_recommendations: list[str] = []
        self.recommendation_active = False
        self.last_outcome = None
        self.recommendation_constraints = {}
        self._next_step_requested = False
        self.faq_candidate = None
        self.feedback_target = None
        self.revision_context = None
        self._feedback_blocked = False
        self.tool_inputs = {}
        self.turn_context = None
        self.unresolved_vehicle_context = False

    def _session_view(self) -> dict:
        return {"current_vehicle": self.current_vehicle,
                "current_vehicles": self.current_vehicles,
                "turn_context": deepcopy(self.turn_context),
                  "tool_inputs": deepcopy(self.tool_inputs),
                "profile": {k: v for k, v in self.profile.items() if v is not None},
                "recommendation_active": self.recommendation_active,
                "purchase_method": self.purchase_method,
                "price_sensitive": self.price_sensitive,
                "pending": self.pending,
                "last_outcome": self.last_outcome,
                "faq_candidate": ({'question': self.faq_candidate['message'],
                                   'key': self.faq_candidate['key'],
                                   'status': 'awaiting_feedback_or_close'}
                                  if self.faq_candidate else None),
                "feedback_target": self.feedback_target,
                "revision_context": self.revision_context,
                "recommendation_constraints": self.recommendation_constraints}

    def _verified_exact_faq_result(self, hit, checks, question, *, intent_decision=None,
                                   intent_trace=None) -> dict:
        row = hit.row
        if hit.reason == 'validated_source_alias':
            self.store.touch_alias(row['canonical_key'], question)
        reason = 'code_verified_exact_cache'
        path = ('verified_exact_cache_after_jev' if intent_decision
                else 'verified_exact_cache_before_intent')
        return {'source': 'faq_hit', 'intents': [row['intent']], '_faq_hit': hit,
                'intent_decision': intent_decision,
                'intent_trace': intent_trace or {'called': False, 'reason': path},
                'faq_gate': {'path': path, 'exact_checks': checks,
                             'initial_validation': {'valid': True, 'reason': hit.reason},
                             'final_validation': {'valid': True, 'reason': hit.reason}},
                'faq_decision': {'selected_key': row['canonical_key'],
                                 'relevance': 'related', 'confidence': 1.0,
                                 'reason': reason},
                'jev_trace': {'called': False, 'reason': path},
                'faq_validation': {'valid': True, 'reason': hit.reason,
                                   'source_verified': True},
                'candidate_search': {'reason': reason, 'selected_keys':
                                     [row['canonical_key']], 'limit': 1},
                'faq_equivalence': {'called': False},
                'routing': {'branch': 'faq_hit', 'reason': reason,
                            'relevance': 'related', 'confidence': 1.0}}

    def _classify_turn(self, message: str, slots: dict, *, require_jev: bool = False,
                       faq_after_jev: bool = False) -> dict:
        intent_decision = None
        intent_trace = None
        exact_hit = None
        exact_checks = []
        exact_checked_before_intent = False
        if require_jev and self.intent_jev is None:
            return {'source': 'intent_clarify', 'intents': [],
                    'intent_decision': {'intent': 'unclear', 'intent_probability': 0.0,
                                        'api_confidence': None,
                                        'accepted': False, 'error_code': 'required_jev_unavailable'},
                    'intent_trace': {'called': False, 'error_code': 'required_jev_unavailable'},
                    'writer': {'called': False, 'applied': False}}
        context_origin = (self.turn_context or {}).get('origin')
        has_turn_parameters = any(slots.get(name) is not None for name in (
            'budget_vnd', 'monthly_income_vnd', 'down_payment_vnd',
            'monthly_payment_limit_vnd', 'term_months', 'daily_km',
            'quoted_amount_vnd')) or bool(slots.get('signed_amount_ambiguous'))
        safe_for_exact_fast_path = (
            not self.pending and not self._pending_followup and
            not self.revision_context and not self.unresolved_vehicle_context and
            context_origin not in {'session', 'unresolved'} and
            not has_turn_parameters)
        if self.mode == 'live' and self.intent_jev and not require_jev:
            if safe_for_exact_fast_path:
                if self.social_faq:
                    social_hit = self.social_faq.exact(slots.get('resolved_question', message))
                    if social_hit and social_hit.get('category') != 'complaint':
                        return {'source': 'social_faq_hit', 'social_entry': social_hit,
                                'intents': [],
                                'social_gate': {'path': 'exact_or_alias_before_jev',
                                                'jev_called': False},
                                'intent_trace': {'called': False,
                                                 'reason': 'code_exact_social_fast_path'},
                                'writer': {'called': False, 'applied': False}}
            if safe_for_exact_fast_path:
                from faq_exact import lookup as exact_lookup
                exact_hit, exact_checks = exact_lookup(
                    self.store, self.data, slots.get('resolved_question', message),
                    slots, key_for)
                exact_checked_before_intent = True
                if (exact_hit and exact_hit.valid and
                        exact_hit.row.get('intent') != 'complaint'):
                    return self._verified_exact_faq_result(
                        exact_hit, exact_checks, slots.get('resolved_question', message))
        if self.mode == 'live' and self.intent_jev:
            try:
                classified = self.intent_jev.classify(message, self._session_view())
                intent_decision = classified['decision']
                intent_trace = classified['trace']
                valid_intents = {
                    'recommend_vehicle', 'compare_vehicles', 'compare_with_gasoline',
                    'vehicle_info', 'battery_policy', 'cost_estimate', 'installment_info',
                    'installment_request', 'deposit_request', 'find_showroom', 'complaint',
                    'smalltalk', 'out_of_scope', 'unclear'}
                if (not isinstance(intent_decision, dict) or
                        intent_decision.get('intent') not in valid_intents):
                    raise ContractError('invalid Jev intent decision')
            except (ProviderError, ContractError, KeyError, TypeError,
                    ValueError, TimeoutError) as exc:
                error_code = getattr(exc, 'error_code', type(exc).__name__)
                intent_decision = {'intent': 'unclear', 'intent_probability': 0.0,
                                   'api_confidence': None,
                                   'accepted': False, 'error_code': error_code}
                intent_trace = {'called': True, 'error_code': error_code}
            intent_probability = intent_decision.get('intent_probability')
            api_confidence = intent_decision.get('api_confidence')
            threshold = intent_decision.get('threshold', 0.6)
            if (intent_decision['intent'] == 'unclear' or
                    intent_decision.get('accepted') is not True or
                    type(intent_probability) not in (int, float) or
                    not math.isfinite(intent_probability) or not 0 <= intent_probability <= 1 or
                    (api_confidence is not None and
                     (type(api_confidence) not in (int, float) or
                      not math.isfinite(api_confidence) or not 0 <= api_confidence <= 1)) or
                    type(threshold) not in (int, float) or
                    not math.isfinite(threshold) or not 0 <= threshold <= 1 or
                    intent_probability < threshold) and not vehicle_domain_signal(message, slots):
                return {'source': 'intent_clarify', 'intents': [],
                        'intent_decision': intent_decision, 'intent_trace': intent_trace,
                        'writer': {'called': False, 'applied': False}}
        if intent_decision and intent_decision.get('intent') == 'smalltalk':
            return {'source': 'social_refusal', 'intents': [],
                    'social_gate': {'path': 'code_template_after_jev', 'jev_called': True},
                    'intent_decision': intent_decision, 'intent_trace': intent_trace,
                    'writer': {'called': False, 'applied': False}}
        if (intent_decision and intent_decision.get('intent') == 'out_of_scope' and
                not vehicle_domain_signal(message, slots)):
            return {'source': 'out_of_scope', 'intents': [],
                    'intent_decision': intent_decision, 'intent_trace': intent_trace,
                    'routing': {'branch': 'out_of_scope', 'reason': 'jev_intent_out_of_scope'},
                    'writer': {'called': False, 'applied': False}}
        if intent_decision and intent_decision.get('intent') in {'deposit_request', 'find_showroom'}:
            from tool_answers import FIELDS
            capability = ('create_deposit' if intent_decision['intent'] == 'deposit_request'
                          else 'find_showroom')
            if capability not in FIELDS:
                return {'source': 'operational_gap', 'intents': [],
                        'intent_decision': intent_decision, 'intent_trace': intent_trace,
                        'missing_capability': capability,
                        'writer': {'called': False, 'applied': False}}
        if re.search(r'giu (?:mau|xe)|con hang|ton kho',
                     slots.get('normalized_message', '')):
            from tool_answers import FIELDS
            if 'check_inventory' not in FIELDS:
                return {'source': 'operational_gap', 'intents': [],
                        'intent_decision': intent_decision, 'intent_trace': intent_trace,
                        'missing_capability': 'check_inventory',
                        'writer': {'called': False, 'applied': False}}
        if re.search(r'\bchot\b|mua ngay', slots.get('normalized_message', '')):
            from tool_answers import FIELDS
            if 'create_order' not in FIELDS:
                return {'source': 'operational_gap', 'intents': [],
                        'intent_decision': intent_decision, 'intent_trace': intent_trace,
                        'missing_capability': 'create_order',
                        'writer': {'called': False, 'applied': False}}
        jev_faq_eligible = (faq_after_jev and safe_for_exact_fast_path and intent_decision and
                intent_decision.get('accepted') is True and
                type(intent_decision.get('intent_probability')) in (int, float) and
                math.isfinite(intent_decision['intent_probability']) and
                type(intent_decision.get('threshold', 0.6)) in (int, float) and
                math.isfinite(intent_decision.get('threshold', 0.6)) and
                intent_decision['intent_probability'] >= intent_decision.get('threshold', 0.6) and
                intent_decision.get('intent') not in {'complaint', 'out_of_scope',
                                                       'unclear', 'smalltalk'})
        if jev_faq_eligible:
            from faq_exact import lookup as exact_lookup
            faq_message = slots.get('resolved_question', message)
            exact_hit, exact_checks = exact_lookup(
                self.store, self.data, faq_message, slots, key_for)
            exact_checked_before_intent = True
            if (exact_hit and exact_hit.valid and
                    exact_hit.row.get('intent') != 'complaint'):
                return self._verified_exact_faq_result(
                    exact_hit, exact_checks, faq_message,
                    intent_decision=intent_decision, intent_trace=intent_trace)
        if self.mode == "offline":
            return classify_offline(slots)
        faq_message = slots.get('resolved_question', message)
        # Reuse only a validated, context-independent FAQ after Jev when enabled.
        faq_reason = ('verified_exact_cache_miss_after_jev' if jev_faq_eligible else
                      'skipped_context_sensitive_faq' if faq_after_jev and
                      not safe_for_exact_fast_path else
                      'skipped_jev_intent_or_confidence' if faq_after_jev else
                      'skipped_by_upstream_jev_priority' if require_jev
                      else 'code_verified_cache_miss' if exact_checked_before_intent
                      else 'skipped_context_sensitive_faq')
        faq_decision = {'selected_key': None, 'relevance': 'uncertain',
                        'confidence': 0.0, 'reason': faq_reason}
        jev_trace = {'called': False, 'reason': 'leader_flow_jev_is_intent_only'}
        faq_gate = {'path': (faq_reason if faq_after_jev else
                            'skipped_by_upstream_jev_priority' if require_jev
                             else 'verified_exact_cache_miss' if exact_checked_before_intent
                             else 'skipped_context_sensitive_faq'), 'exact_checks': exact_checks,
                    'initial_validation': {'valid': False, 'reason': 'no_faq_selected'},
                    'final_validation': {'valid': False, 'reason': 'no_faq_selected'}}
        boundary = {'faq_decision': faq_decision, 'jev_trace': jev_trace,
                    'intent_decision': intent_decision, 'intent_trace': intent_trace,
                    'faq_gate': faq_gate,
                    'faq_validation': {'valid': False, 'reason': 'no_faq_selected'},
                    'candidate_search': {'reason': faq_reason},
                    'faq_equivalence': {'called': False,
                                        'reason': 'leader_flow_uses_code_cache_only'},
                    'routing': {'branch': 'ai', 'reason': faq_reason}}
        if intent_decision and intent_decision.get('intent') == 'out_of_scope':
            boundary['routing'] = {'branch': 'ai',
                                   'reason': 'vehicle_signal_overrides_out_of_scope_hint'}
        if slots.get('feature'):
            from source_answers import feature_coverage
            coverage = feature_coverage(self.data, slots['feature'])
            explicit = slots.get('explicit_vehicles') or []
            if coverage and (intent_decision or {}).get('intent') == 'vehicle_info' and not (
                    slots.get('budget_vnd') is not None or slots.get('attribute') or
                    slots.get('negated_feature') or len(explicit) > 1):
                candidates = (coverage['fact_ids'] if explicit else
                              coverage['positive_fact_ids'])
                if explicit:
                    candidates = [id_ for id_ in candidates
                                  if id_.startswith(f'catalog:{explicit[0]}:feature:')]
                if candidates and len(candidates) <= 20:
                    chosen = set(candidates)
                    records = [row for row in evidence_pool(self.data) if row['id'] in chosen]
                    if len(records) == len(chosen):
                        return {'source': 'ai_sources', 'intents': [],
                                'source_selection': {'status': 'direct',
                                    'selected_ids': [row['id'] for row in records],
                                    'price_query': None, 'tool_requests': []},
                                'selected_evidence': records, 'feature_coverage': coverage,
                                'source_recovery_by_code': {'status': 'direct',
                                    'reason': 'verified_structured_feature'}, **boundary}
            if coverage and not coverage['fact_ids'] and not coverage['document_ids']:
                return {'source': 'feature_gap', 'intents': [],
                        'source_selection': {'status': 'none', 'selected_ids': [],
                                             'price_query': None, 'tool_requests': []},
                        'selected_evidence': [], 'feature_coverage': coverage,
                        **boundary}
        from source_answers import structured_question_facts
        structured = structured_question_facts(
            self.data, message, slots, (intent_decision or {}).get('intent'))
        if structured:
            return {'source': 'ai_sources', 'intents': [],
                    'source_selection': {'status': 'direct',
                        'selected_ids': [row['id'] for row in structured],
                        'price_query': None, 'tool_requests': []},
                    'selected_evidence': structured,
                    'source_recovery_by_code': {'status': 'direct',
                        'reason': 'explicit_structured_property'}, **boundary}
        from source_answers import battery_chemistry_summary
        chemistry_summary = battery_chemistry_summary(
            self.data, slots, (intent_decision or {}).get('intent'))
        if chemistry_summary:
            return {'source': 'ai_sources', 'intents': [],
                    'source_selection': {'status': 'direct',
                        'selected_ids': [row['id'] for row in chemistry_summary],
                        'price_query': None, 'tool_requests': []},
                    'selected_evidence': chemistry_summary,
                    'source_recovery_by_code': {'status': 'direct',
                        'reason': 'verified_battery_chemistry_summary'}, **boundary}
        if (len(slots.get('explicit_vehicles') or []) == 1 and
                slots.get('battery_count') is not None and
                not slots.get('compare_battery_options') and
                (re.search(r'\d+\s*km|tam hoat dong|quang duong',
                           slots.get('normalized_message', '')) or
                 re.search(r'(?:di|chay) duoc', slots.get('normalized_message', ''))
                 and re.search(r'km|bao xa|bao nhieu|may',
                               slots.get('normalized_message', ''))) and
                (intent_decision or {}).get('intent') in {'vehicle_info', 'battery_policy'}):
            entity = slots['explicit_vehicles'][0]
            matching_range = [row for row in evidence_pool(self.data)
                              if row['entity_id'] == entity and row['field'] == 'range_km'
                              and any(c['field'] == 'battery_count' and
                                      c['value'] == slots['battery_count']
                                      for c in row['conditions'])]
            if not matching_range:
                return {'source': 'range_gap', 'intents': [],
                        'missing_range_entity': entity,
                        'missing_battery_count': slots['battery_count'], **boundary}
        if (slots.get('policy_topic') == 'rental' and
                not slots.get('explicit_vehicles') and
                (intent_decision or {}).get('intent') in {'battery_policy', 'vehicle_info'}):
            rental_rows = [row for row in evidence_pool(self.data)
                           if row['field'] == 'policy:rental']
            if len(rental_rows) == 1:
                return {'source': 'ai_sources', 'intents': [],
                        'source_selection': {'status': 'direct',
                            'selected_ids': [rental_rows[0]['id']],
                            'price_query': None, 'tool_requests': []},
                        'selected_evidence': rental_rows,
                        'source_recovery_by_code': {'status': 'direct',
                            'reason': 'verified_policy_fact'}, **boundary}
        from source_answers import attribute_shortlist
        shortlist = attribute_shortlist(
            self.data, slots, (intent_decision or {}).get('intent'))
        if shortlist:
            return {'source': 'ai_sources', 'intents': [],
                    'source_selection': {'status': 'direct',
                        'selected_ids': [row['id'] for row in shortlist],
                        'price_query': None, 'tool_requests': []},
                    'selected_evidence': shortlist,
                    'source_recovery_by_code': {'status': 'direct',
                        'reason': 'verified_attribute_shortlist'}, **boundary}
        if callable(getattr(self.writer, 'plan_sources', None)):
            boundary['routing'] = {**boundary['routing'], 'branch': 'ai',
                                   'reason': 'ai_source_selection'}
            try:
                from tool_answers import FIELDS, planner_tool_contract, repair_request_refs
                pool = evidence_pool(self.data)
                refs = inputs_for(message, self.data, slots, self.tool_inputs) if self.tools_enabled else {}
                intent_hint = None
                if intent_decision:
                    intent_hint = {'intent': intent_decision['intent'],
                                   'intent_probability': intent_decision['intent_probability'],
                                   'api_confidence': intent_decision.get('api_confidence'),
                                   'threshold': intent_decision.get('threshold', 0.6),
                                   'advisory_only': True}
                source_request = {'question': message, 'context': self._session_view(),
                    'resolved_question': faq_message,
                    'intent_hint': intent_hint,
                    'query_facets': {'feature': slots.get('feature'),
                                     'attribute': slots.get('attribute'),
                                     'budget_vnd_present': slots.get('budget_vnd') is not None,
                                     'intent': (intent_decision or {}).get('intent')},
                    'evidence': [{k: v for k, v in r.items() if k != 'sources'} |
                                 {'source_ids': [s['source_id'] for s in r['sources']]} for r in pool],
                    'tools_enabled': self.tools_enabled}
                if self.tools_enabled:
                    source_request.update({'tool_capabilities': {k: sorted(v) for k, v in FIELDS.items()},
                                           'tool_contract': planner_tool_contract(),
                                           'tool_input_refs': refs})
                from source_context import plan_with_context
                response, context_trace = plan_with_context(
                    self.writer, source_request, pool, tools_enabled=self.tools_enabled)
                boundary['source_context'] = context_trace
                if not self.tools_enabled:
                    boundary['tool_execution'] = {'enabled': False,
                        'suppressed_requests': context_trace.get('suppressed_tool_requests', 0),
                        'route': 'AI source selection and grounded writer'}
                selection = response['selection']
                feedback = response.get('feedback')
                if feedback is not None:
                    assessment = validate_feedback(feedback)
                    boundary['source_feedback'] = {'called': True, 'applied': True,
                        'shared_call': 'source_selection', 'assessment': assessment}
                    if (self.feedback_target and assessment['kind'] == 'reject'
                            and assessment['refers_to_answer']):
                        key = self.feedback_target.get('faq_key')
                        if key:
                            self.store.dispute(key)
                        self.revision_context = {**self.feedback_target, 'feedback': message, 'replaces_key': key,
                                                 'changes_request': assessment['has_new_request']}
                        self.faq_candidate = None
                        boundary['source_feedback']['disputed_key'] = key
                    elif self.feedback_target and confirms_answer(assessment):
                        key = self.feedback_target.get('faq_key')
                        boundary['source_feedback']['confirmed_key'] = key if key and self.store.confirm(key) else None
                        return {'source': 'source_feedback', 'intents': [], **boundary}
                    elif (assessment['kind'] == 'other' and assessment['has_new_request']
                          and not assessment['refers_to_answer'] and assessment['confidence'] >= 0.9):
                        self.revision_context = None
                evidence_question = (self.revision_context or {}).get('question', message)
                if (self.revision_context or {}).get('changes_request'):
                    evidence_question += '\n' + message
                requests, request_error = [], None
                if isinstance(selection, dict) and selection.get('tool_requests'):
                    try:
                        proposed_requests, ref_repairs = repair_request_refs(selection['tool_requests'], refs)
                        requests = validate_requests(proposed_requests, refs, message)
                        if ref_repairs:
                            boundary['tool_reference_repairs'] = ref_repairs
                    except (ValueError, KeyError, TypeError) as exc:
                        request_error = {'type': type(exc).__name__, 'reason': str(exc)}
                from source_recovery import recover
                source_request['context'] = self._session_view()
                # A repair call must see only evidence opened by the bounded
                # planner, never the full pool kept locally for ID validation.
                opened_ids = set(context_trace['opened_ids'])
                source_request['evidence'] = [row for row in source_request['evidence']
                                              if row['id'] in opened_ids]
                selection, selected, recovery, evidence_error = recover(
                    selection, pool, evidence_question, self.writer, source_request)
                if recovery['applied'] or recovery['retried']:
                    boundary['source_recovery'] = recovery
                if evidence_error:
                    selection = selection if isinstance(selection, dict) else {}
                    # Evidence IDs and tool requests are independent proposals. A bad
                    # evidence shortlist must not discard a valid deterministic tool plan.
                    selection = {**selection, 'status': 'none', 'selected_ids': [],
                                 'price_query': None, 'tool_requests': selection.get('tool_requests', [])}
                    if not requests:
                        return {'source': 'ai_sources', 'source_error': evidence_error['reason'],
                                'source_selection_error': evidence_error,
                                'source_selection': selection, 'selected_evidence': [], **boundary}
                if request_error:
                    selection = {**selection, 'tool_requests': []}
                    selection['status'] = 'related_only' if selected else 'none'
                if evidence_error:
                    boundary['source_selection_error'] = evidence_error
                if request_error:
                    boundary['tool_request_error'] = request_error
                return {'source': 'tool_plan' if requests else 'ai_sources',
                        'source_selection': selection, 'selected_evidence': selected,
                        'tool_requests': requests, 'tool_input_refs': refs, 'query_frame': None,
                        'planner_usage': response.get('usage') or {}, **boundary}
            except (ProviderError, ValueError, KeyError, TypeError, ContractError) as exc:
                return {'source': 'ai_sources', 'source_error': str(exc),
                        'source_selection': {'status': 'none', 'selected_ids': [], 'price_query': None,
                                             'tool_requests': []}, 'selected_evidence': [], **boundary}
        if self.revision_context:
            boundary['routing'] = {**boundary['routing'], 'branch': 'ai', 'reason': 'user_rejected_answer'}
        if self._next_step_requested:
            boundary['routing'] = {**boundary['routing'], 'branch': 'ai',
                                   'reason': 'verified_session_next_step'}
        kind = session_kind(slots)
        if kind and boundary['routing']['branch'] == 'ai' and callable(
                getattr(self.writer, 'assess_session', None)):
            try:
                session_review = self.writer.assess_session({'question': message, 'context': self._session_view()})
                assessment = session_review['assessment']
                boundary['session_review'] = session_review
                if assessment['kind'] != kind or assessment['confidence'] < 0.9:
                    kind = None
            except (ProviderError, ValueError, KeyError, TypeError, TimeoutError):
                boundary['session_review'] = {'error': 'session_assessment_failed'}
                kind = None
        if callable(getattr(self.writer, 'plan', None)) and kind:
            boundary['routing'] = {**boundary['routing'], 'branch': 'session',
                                   'reason': 'verified_' + kind + '_only'}
            return {'source': 'typed_session_turn', 'message_type': kind,
                    'intents': [], 'needs_clarification': False, 'multi_intent': False,
                    **boundary}
        if boundary["routing"]["branch"] == "out_of_scope":
            return {"source": "out_of_scope", "intents": [], **boundary}
        if callable(getattr(self.writer, "plan", None)):
            try:
                catalog = [{"vehicle_id": vehicle["vehicle_id"], "name": vehicle["name"]}
                           for vehicle in self.data.vehicles]
                proposal = self.writer.plan(message, self._session_view(), slots, catalog)
                if proposal.get('tool_requests'):
                    if not self.tools_enabled:
                        return {'source': 'evidence_fallback', 'intents': [],
                                'planner_error': 'tool_execution_temporarily_disabled', **boundary}
                    refs = inputs_for(message, self.data, slots, self.tool_inputs)
                    requests = validate_requests(proposal['tool_requests'], refs, message)
                    extra = proposal.get('frame')
                    if extra is not None:
                        extra = validate_planner_frame(extra, message=message, slots=slots,
                                                       catalog_ids=set(self.data.by_id))
                    return {'source': 'tool_plan', 'tool_requests': requests,
                            'tool_input_refs': refs, 'query_frame': extra,
                            'planner_usage': proposal.get('usage', {}), **boundary}
                frame = validate_planner_frame(proposal["frame"], message=message,
                                               slots=slots, catalog_ids=set(self.data.by_id))
            except (ProviderError, ContractError, ValueError, TypeError, KeyError) as exc:
                if locals().get('proposal', {}).get('tool_requests'):
                    return {'source': 'tool_plan', 'tool_requests': [], 'tool_input_refs': {},
                            'query_frame': None, 'planner_error': str(exc), **boundary}
                if callable(getattr(self.writer, 'assess_evidence', None)):
                    return {'source': 'evidence_fallback', 'intents': [],
                            'planner_error': str(exc),
                            'rejected_query_frame': locals().get('proposal', {}).get('frame'), **boundary}
                return {"source": "unresolved", "intents": [],
                        "planner_error": str(exc), **boundary}
            if frame["operation"] == "clarify":
                return {"source": "planner_clarify", "intents": [],
                        "query_frame": frame, "planner_usage": proposal.get("usage") or {},
                        **boundary}
            if frame["operation"] == "out_of_scope":
                return {"source": "out_of_scope", "intents": [],
                        "query_frame": frame, "planner_usage": proposal.get("usage") or {},
                        **boundary}
            budgets = {(c['value'], c['operator']) for u in frame['question_units']
                       if u['operation'] == 'recommend' for c in u['conditions']
                       if c['field'] == 'purchase_budget'}
            if len(budgets) > 1:
                return {'source': 'planner_unsupported', 'intents': [],
                        'planner_error': 'conflicting_purchase_budgets',
                        'query_frame': frame, **boundary}
            labels = frame_labels(frame, slots)
            return {**labels, 'source': 'query_frame', 'query_frame': frame,
                    'execution': 'session' if labels['message_type'] == 'profile' else 'evidence_executor',
                    'planner_usage': proposal.get('usage') or {}, **boundary}
        return {'source': 'unresolved', 'intents': [], 'planner_error': 'planner_interface_required', **boundary}

    def answer(self, message: str, *, require_jev: bool = False,
               faq_after_jev: bool = False) -> dict:
        """Answer a turn; the upstream rule router can require Jev before any FAQ lookup."""
        if type(require_jev) is not bool:
            raise TypeError('require_jev must be a bool')
        if type(faq_after_jev) is not bool or (faq_after_jev and not require_jev):
            raise ValueError('faq_after_jev requires require_jev=True')
        if require_jev and self.mode != 'live':
            raise ValueError('require_jev requires live mode')
        before = json.loads(json.dumps(self._session_view()))
        self.turn_context = None
        self._next_step_requested = bool(self.recommendation_active and self.profile['budget_vnd']
            and next_step_request(parse_message(message, self.data, self.current_vehicles), self.last_outcome))
        try:
            prior_candidate = self.faq_candidate
            prior_target = self.feedback_target
            if self.mode == 'live' and callable(getattr(self.writer, 'plan_sources', None)):
                result, feedback_trace = None, None
            else:
                result, feedback_trace = self._feedback_turn(message)
            if result is None:
                result = self._answer_with_pending(message, require_jev=require_jev,
                                                   faq_after_jev=faq_after_jev)
                if (feedback_trace and feedback_trace.get('continuing_without_confirmation')
                        and result.get('decision', {}).get('source') in {'query_frame', 'tool_plan'}
                        and ((result.get('decision', {}).get('query_frame') or {}).get('question_units')
                             or result.get('tool_requests'))
                        and result.get('evidence_review', {}).get('applied')):
                    # A validated planner/evidence turn can resolve an inconclusive
                    # feedback classifier as an actual new question.
                    new_candidate = self.faq_candidate
                    self.faq_candidate = prior_candidate
                    feedback_trace['previous_faq_save'] = self._commit_candidate('topic_change')
                    self.faq_candidate = new_candidate if new_candidate is not prior_candidate else None
                    feedback_trace['continuing_without_confirmation'] = False
                if self._feedback_blocked:
                    # Failed feedback analysis must not be interpreted as silence.
                    self.faq_candidate = None
                self.feedback_target = ({'question': result.get('answered_question') or (self.revision_context or {}).get('question', message),
                                         'answer': result['answer'],
                                         'faq_key': result.get('faq_key') or result.get('faq_save', {}).get('key')}
                                        if result.get('route') not in {'empty', 'too_long', 'feedback',
                                                                       'social_faq_hit', 'social_refusal'}
                                        else self.feedback_target)
                if feedback_trace and feedback_trace.get('continuing_without_confirmation'):
                    if self.faq_candidate is prior_candidate:
                        # Social/unclear turns do not replace the factual answer being reviewed.
                        self.feedback_target = prior_target
            if feedback_trace:
                result['feedback_review'] = feedback_trace
            decision = result.get('decision', {})
            if decision.get('source_feedback'):
                result['feedback_review'] = decision['source_feedback']
            frame = decision.get('query_frame') or {}
            if frame.get('operation') in {'lookup', 'list', 'compare', 'explain', 'minimum', 'maximum', 'multi', 'out_of_scope'} or (
                    result.get('route') in {'faq_hit', 'faq_review_hit', 'out_of_scope', 'no_purchase', 'cancelled'}):
                self.recommendation_active = False
                self.last_outcome = None
            # Keep the prior factual outcome through social turns/clarification.
            if result.get('evidence_bundles'):
                self.last_outcome = {'operation': frame.get('operation'),
                                     'question': message, 'query_frame': frame,
                                     'answer_statuses': [u['status'] for u in result.get('evidence_review', {}).get(
                                         'assessment', {}).get('units', [])],
                                     'statuses': [b['status'] for b in result['evidence_bundles']],
                                     'missing': [m for b in result['evidence_bundles'] for m in b['missing']],
                                     'answer': result['answer'], 'citations': result.get('citations', [])}
            if decision.get('source') == 'ai_sources' and not decision.get('source_error'):
                self.last_outcome = {'operation': 'ai_sources', 'question': message,
                                     'answer': result['answer'], 'citations': result.get('citations', []),
                                     'source_selection': decision['source_selection']}
                entity_ids = list(dict.fromkeys(r['entity_id'] for r in decision.get('selected_evidence', [])
                                                if r['entity_id']))
                if entity_ids and (self.turn_context or {}).get('origin') not in {'explicit', 'session', 'unresolved'}:
                    self.current_vehicles = entity_ids
                    self.current_vehicle = entity_ids[0] if len(entity_ids) == 1 else None
                    self.unresolved_vehicle_context = False
            if self.turn_context is not None:
                result['context_resolution'] = deepcopy(self.turn_context)
                decision['turn_context'] = deepcopy(self.turn_context)
            result['session'] = json.loads(json.dumps(self._session_view()))
            result['session_changes'] = {k: {'before': before.get(k), 'after': v}
                                         for k, v in result['session'].items() if before.get(k) != v}
            return result
        finally:
            self._next_step_requested = False
            self._feedback_blocked = False

    def _commit_candidate(self, event):
        candidate = self.faq_candidate
        self.faq_candidate = None
        if not candidate:
            return {'saved': False, 'reason': 'no_verified_candidate'}
        try:
            fresh_data = DataSource(self.data.root)
        except (OSError, ValueError, KeyError, TypeError):
            return {'saved': False, 'reason': 'source_revalidation_failed'}
        if fresh_data.fingerprint != candidate['fingerprint']:
            return {'saved': False, 'reason': 'source_changed'}
        try:
            saved = save_public(self.store, fresh_data, **candidate['args'], commit_reason=event,
                                replaces_key=candidate.get('replaces_key'))
        except sqlite3.Error:
            self.faq_candidate = candidate
            return {'saved': False, 'reason': 'database_write_failed'}
        if saved['saved']:
            self.revision_context = None
        return saved

    def close_session(self):
        """Explicit CLI close is the user's agreed no-feedback save event."""
        save = self._commit_candidate('session_close')
        self.feedback_target = None
        return {**self._simple('Đã kết thúc phiên.', 'session_close', {'source': 'session_close'}),
                'faq_save': save, 'session': deepcopy(self._session_view())}

    def _feedback_turn(self, message):
        if len(message) > 1000:
            self.faq_candidate = None
            return None, {'called': False, 'applied': False, 'reason': 'feedback_too_long'}
        if (not self.feedback_target or not message.strip() or len(message) > 1000
                or self.mode != 'live'):
            return None, None
        trace = {'called': False, 'applied': False}
        if not callable(getattr(self.writer, 'assess_feedback', None)):
            trace['reason'] = 'provider_interface_unavailable'
            self.faq_candidate = None
            return None, trace
        trace['called'] = True
        try:
            response = self.writer.assess_feedback({**self.feedback_target, 'feedback': message})
            feedback = validate_feedback(response['feedback'])
            trace.update({'applied': True, 'assessment': feedback, 'usage': response.get('usage') or {}})
        except (ProviderError, ValueError, KeyError, TypeError, TimeoutError) as exc:
            trace['reason'] = type(exc).__name__
            self.faq_candidate = None
            self._feedback_blocked = True
            return None, trace
        if feedback['kind'] == 'reject' and feedback['refers_to_answer']:
            key = self.feedback_target.get('faq_key')
            if key:
                self.store.dispute(key)
            self.revision_context = {**self.feedback_target, 'feedback': message, 'replaces_key': key}
            self.faq_candidate = None
            self.pending = None
            return None, trace
        if not confirms_answer(feedback):
            if feedback['has_new_request'] and feedback['confidence'] >= 0.9:
                trace['previous_faq_save'] = self._commit_candidate('topic_change')
                self.feedback_target = None
                self.revision_context = None
                return None, trace
            trace['continuing_without_confirmation'] = True
            return None, trace
        save = self._commit_candidate('explicit_accept')
        self.feedback_target = None
        return {**self._simple('Cảm ơn bạn đã xác nhận. ' + (
                    'Đáp án đã được kiểm chứng và lưu vào FAQ.' if save['saved'] else
                    'Đáp án này chưa đủ điều kiện lưu vào FAQ dùng chung.'),
                    'feedback', {'source': 'ai_feedback', 'intents': []}),
                'faq_save': save, 'writer': {'called': False, 'applied': False}}, trace

    def _answer_with_pending(self, message: str, *, require_jev: bool = False,
                             faq_after_jev: bool = False) -> dict:
        if not message.strip() or len(message) > 1000:
            return self._answer_turn(message, require_jev=require_jev,
                                     faq_after_jev=faq_after_jev)
        if self.mode == 'live' and callable(getattr(self.writer, 'plan_sources', None)):
            # Give AI the original wording and session; lexical resume rules no longer gate it.
            result = self._answer_turn(message, require_jev=require_jev,
                                       faq_after_jev=faq_after_jev)
            self.pending = None
            result['clarification'] = {'reason': 'ai_session_context', 'resumed': False}
            return result
        previous = self.pending
        reason, attempts = "none", 0
        effective = message
        if self.revision_context:
            effective = self.revision_context['question'] + '\nPhản hồi cần xử lý: ' + message
        followup = budget_followup(parse_message(message, self.data, self.current_vehicles),
                                   self._session_view()) if not previous else None
        if followup:
            effective = followup['effective_message']
            reason = 'session_budget_replacement'
        self._pending_followup = False
        if previous:
            merged, reason = resume(previous, message, parse_message(
                message, self.data, self.current_vehicles))
            if merged:
                effective = merged
                attempts = previous["attempts"] + 1
                self._pending_followup = True
            elif reason in {"unrelated_reply", "too_long"} and (
                    self.mode == 'offline' or not callable(getattr(self.writer, 'assess_evidence', None))):
                previous["attempts"] += 1
                if previous["attempts"] < MAX_ATTEMPTS:
                    return self._simple(previous["clarification_question"], "clarify",
                                        {"source": "pending_retry", "intents": []})
                self.pending = None
                return self._simple("Câu chờ đã hết hiệu lực. Bạn gửi lại câu hỏi đầy đủ nhé.",
                                    "clarify", {"source": "pending_expired", "intents": []})
            elif reason == "cancelled":
                self.pending = None
                return self._simple("Đã hủy câu đang chờ. Bạn muốn hỏi gì tiếp?", "cancelled",
                                    {"source": "pending_cancelled", "intents": []})
        self.pending = previous if self.mode == 'live' and reason == 'unrelated_reply' else None
        try:
            result = self._answer_turn(effective, require_jev=require_jev,
                                       faq_after_jev=faq_after_jev)
            self.pending = None
            if result.get("route") in {"clarify", "needs_info", "needs_vehicle",
                                       "profile_needs_detail", "session_only", "jev_uncertain"} and not (
                    result.get('decision', {}).get('source') == 'typed_session_turn'):
                question = result["answer"]
                # Keep only the next clarification, not a factual answer paragraph.
                if "?" in question:
                    question = question[:question.rfind("?") + 1].split(". ")[-1].strip()
                if len(question) > 250:
                    question = "Bạn nói rõ mẫu xe và điều kiện cần hỏi nhé?"
                self.pending = make_pending(effective, parse_message(
                    effective, self.data, self.current_vehicles), question, attempts)
            result["clarification"] = {"reason": reason, "resumed": self._pending_followup,
                                       "pending": self.pending is not None}
            if effective != message:
                result['context_resolution'] = {'original_message': message,
                                                'effective_message': effective, 'reason': reason}
            return result
        finally:
            self._pending_followup = False

    def _answer_turn(self, message: str, *, require_jev: bool = False,
                     faq_after_jev: bool = False) -> dict:
        if not message.strip():
            return {"answer": "Hãy nhập một câu hỏi.", "citations": [], "route": "empty"}
        if len(message) > 1000:
            return {"answer": "Câu hỏi quá dài; vui lòng gửi tối đa 1.000 ký tự.",
                    "citations": [], "route": "too_long"}
        if self.mode == 'live' and callable(getattr(self.writer, 'plan_sources', None)):
            from turn_context import resolve_vehicle_turn
            parsed, self.turn_context = resolve_vehicle_turn(
                message, self.data, self.current_vehicles, self.unresolved_vehicle_context)
            if self.turn_context['origin'] in {'explicit', 'catalog', 'unresolved'}:
                self.current_vehicles = list(self.turn_context['vehicle_ids'])
                self.current_vehicle = self.current_vehicles[0] if len(self.current_vehicles) == 1 else None
                self.unresolved_vehicle_context = self.turn_context['unresolved']
        else:
            parsed = parse_message(message, self.data, self.current_vehicles)
        if explanation_followup(parsed, self.last_outcome):
            original_slots = parse_message(self.last_outcome.get('question', ''), self.data)
            parsed['context_fields'] = sorted(requested_topics(original_slots))
        q = parsed["normalized_message"]
        if not callable(getattr(self.writer, 'plan_sources', None)) and parsed["signed_amount_ambiguous"] and (
                self.mode == 'offline' or not callable(getattr(self.writer, 'assess_evidence', None))):
            detail = ("giá/số tiền" if re.search(r"trieu|tr\b|vnd|dong", q)
                      else "tốc độ")
            return self._simple(f"Dấu âm trước {detail} chưa rõ nghĩa. Bạn muốn hỏi "
                                "mức bằng, dưới mức đó, hay chênh lệch giảm? "
                                "Bạn nói rõ mẫu xe và điều kiện nhé.",
                                "clarify", {"source": "typed_condition_guard", "intents": []})
        if not callable(getattr(self.writer, 'plan_sources', None)) and re.search(r"\b(?:khong|chua)\s+muon\s+mua\b", q):
            self.recommendation_active = False
            return self._simple("Mình hiểu bạn chưa muốn mua xe. Nếu cần, mình có thể "
                                "trả lời thông tin về một mẫu xe cụ thể.",
                                "no_purchase", {"source": "negated_purchase_guard", "intents": []})
        if re.search(r"\btra thang\b", q) and parsed["price_context"] != "installment":
            self.purchase_method = "cash"
        installment_requested = (parsed["price_context"] == "installment" or
                re.search(r"gop toi da|muc gop|gop moi thang", q) or
                (self.purchase_method == "installment" and parsed.get("term_months") is not None))
        if installment_requested and self.mode == 'offline':
            return self._installment(parsed)
        decision = self._classify_turn(message, parsed, require_jev=require_jev,
                                       faq_after_jev=faq_after_jev)
        if decision['source'] == 'intent_clarify':
            prompt = ('Mình chưa xác định chắc mục đích của bạn. Bạn muốn hỏi thông tin xe, '
                      'so sánh, chi phí/trả góp, tìm showroom hay phản ánh sự cố?')
            return self._simple(prompt, 'clarify', decision)
        if decision['source'] == 'feature_gap':
            self.faq_candidate = None
            feature = parsed['feature']
            label = {'ABS': 'ABS', 'usb_charging': 'cổng sạc USB',
                     'reverse': 'số lùi', 'auto_hold': 'giữ phanh tự động',
                     'side_stand_sensor': 'cảm biến chân chống',
                     'pedals': 'bàn đạp'}.get(feature, feature)
            explicit = parsed.get('explicit_vehicles') or []
            if len(explicit) == 1:
                name = self.data.by_id[explicit[0]]['name']
                answer = f'Dữ liệu P-148 đã tra chưa xác nhận {name} có hay không có {label}.'
            else:
                answer = f'Trong dữ liệu P-148 đã tra, mình chưa tìm thấy thông tin xác nhận mẫu xe nào có {label}.'
            if parsed.get('budget_vnd') is not None:
                answer += ' Vì vậy mình chưa thể lọc xe theo cả tính năng và mức giá bạn nêu.'
            return {'answer': answer, 'citations': [], 'source_details': [],
                    'route': 'no_evidence', 'decision': decision,
                    'units': [{'status': 'no_evidence', 'route': 'code_feature_coverage'}],
                    'writer': {'called': False, 'applied': False},
                    'faq_save': {'saved': False, 'reason': 'feature_not_verified'},
                    'mode': self.mode}
        if decision['source'] == 'range_gap':
            name = self.data.by_id[decision['missing_range_entity']]['name']
            count = decision['missing_battery_count']
            return {'answer': (f'Dữ liệu P-148 chưa xác nhận tầm hoạt động của {name} '
                               f'ở cấu hình {count} pin; không thể nhân số km của cấu hình khác để kết luận.'),
                    'citations': [], 'source_details': [], 'route': 'no_evidence',
                    'decision': decision,
                    'writer': {'called': False, 'applied': False},
                    'faq_save': {'saved': False, 'reason': 'range_configuration_not_verified'},
                    'mode': self.mode}
        if decision['source'] == 'operational_gap':
            intent = (decision.get('intent_decision') or {}).get('intent')
            entities = parsed.get('explicit_vehicles') or []
            product_link = ''
            if len(entities) == 1:
                vehicle = self.data.by_id[entities[0]]
                source_id = vehicle.get('source_summary', {}).get('primary_product_source_id')
                source = self.data.sources.get(source_id) if source_id else None
                if source and source.get('url'):
                    product_link = (f" Trang sản phẩm {vehicle['name']}: "
                                    f"[{source['url']}]({source['url']}).")
            if decision.get('missing_capability') == 'check_inventory':
                color_note = ''
                if len(entities) == 1:
                    vehicle = self.data.by_id[entities[0]]
                    colors = vehicle.get('colors', {}).get('value') or []
                    matching = [color for color in colors
                                if normalized(color) in parsed.get('normalized_message', '')]
                    if matching:
                        color_note = (f"Catalog {vehicle['name']} liệt kê màu "
                                      f"{', '.join(matching)}. ")
                answer = (color_note + 'Data P-148 không có tồn kho hoặc chức năng giữ xe; '
                          'cần xác nhận với điểm bán chính thức.' + product_link)
            elif (intent == 'find_showroom' and product_link and
                  re.search(r'\blink\b|trang (?:mua|san pham)|website',
                            parsed.get('normalized_message', ''))):
                answer = ('Đây là trang sản phẩm từ nguồn catalog chính thức.' + product_link +
                          ' Data P-148 chưa xác nhận đây là đường đặt cọc trực tiếp; '
                          'hãy kiểm điều khoản với kênh bán hàng chính thức.')
            elif decision.get('missing_capability') == 'create_order':
                answer = ('Mình chưa thể tạo đơn hàng trong trang thử. Trước khi chốt, '
                          'hãy kiểm giá theo cấu hình, tồn kho, màu, giấy tờ và điều khoản '
                          'giao/đặt cọc với điểm bán chính thức.' + product_link)
            elif intent == 'find_showroom':
                answer = ('Data P-148 hiện không có địa chỉ, tọa độ hoặc tồn kho cửa hàng '
                          'để xác định điểm bán gần bạn hay giữ xe. Hãy kiểm tra với '
                          'kênh bán hàng chính thức.' + product_link)
            else:
                answer = ('Trang thử hiện không có chức năng tạo đặt cọc hoặc thu tiền; '
                          'Data P-148 cũng chưa xác nhận mức cọc, điều khoản và thời điểm giao xe. '
                          'Hãy xác nhận các mục này qua kênh bán hàng chính thức trước khi thanh toán.'
                          + product_link)
            return {'answer': answer, 'citations': [], 'source_details': [],
                    'route': 'needs_official_channel', 'decision': decision,
                    'writer': {'called': False, 'applied': False},
                    'faq_save': {'saved': False, 'reason': 'external_transaction_or_store_data_missing'},
                    'mode': self.mode}
        if decision['source'] == 'social_faq_hit':
            return {**self._simple(decision['social_entry']['answer'], 'social_faq_hit', decision),
                    'units': [{'intent': decision['social_entry']['category'],
                               'route': 'social_faq_hit', 'status': 'matched',
                               'social_key': decision['social_entry']['key']}],
                    'writer': {'called': False, 'applied': False}}
        if decision['source'] == 'social_refusal':
            return {**self._simple('Mình chưa tìm thấy câu trả lời xã giao phù hợp trong bộ câu hỏi hiện có.',
                                   'social_refusal', decision),
                    'units': [{'status': 'no_match', 'route': 'social_faq'}],
                    'writer': {'called': False, 'applied': False}}
        if decision['source'] == 'source_feedback':
            return {**self._simple('Đã ghi nhận phản hồi của bạn.', 'feedback', decision),
                    'writer': {'called': False, 'applied': False},
                    'faq_save': {'saved': False, 'reason': 'already_saved'}}
        if decision['source'] == 'ai_sources':
            return self._source_answer(message, parsed, decision)
        if decision['source'] == 'tool_plan':
            if not self.tools_enabled:
                safe = {**decision, 'source': 'ai_sources',
                        'source_selection': {'status': 'none', 'selected_ids': [],
                                             'price_query': None, 'tool_requests': []},
                        'selected_evidence': [],
                        'source_error': 'tool_execution_temporarily_disabled'}
                return self._source_answer(message, parsed, safe)
            return self._tool_answer(message, parsed, decision)
        if decision['source'] in {'evidence_fallback', 'unresolved', 'planner_unsupported'} and (
                self.mode == 'live' and callable(getattr(self.writer, 'assess_evidence', None))):
            bundles = [{'status': 'no_evidence', 'facts': [],
                        'missing': ['Kế hoạch chưa giữ đúng yêu cầu của câu hỏi; không đưa danh sách chưa lọc.']}]
            return self._review_answer(message, parsed, decision, bundles)
        if self.mode == 'offline' and self._next_step_requested:
            return self._recommendation_next_steps({'source': 'session_next_steps', **decision})
        if decision["source"] == "faq_hit":
            hit = decision.pop("_faq_hit")
            items = hit.items
            review_only = hit.row['status'] == 'review_only'
            warning = 'FAQ này chưa được kiểm chứng đầy đủ; hãy đối chiếu nguồn hoặc cung cấp thêm thông tin trước khi quyết định.'
            display_items = ([{'text': warning, 'sources': []}] + items) if review_only else items
            answer, citations = render(display_items)
            self.store.touch(hit.row["canonical_key"])
            if parsed["explicit_vehicles"]:
                self.current_vehicles = parsed["explicit_vehicles"]
                self.current_vehicle = (self.current_vehicles[0]
                                        if len(self.current_vehicles) == 1 else None)
            if hit.row["intent"] == "variants" and len(parsed["vehicles"]) == 1:
                family = self.data.name_prefix_models(parsed["vehicles"][0])
                self.current_vehicles = [vehicle["vehicle_id"] for vehicle in family]
                self.current_vehicle = (self.current_vehicles[0]
                                        if len(self.current_vehicles) == 1 else None)
            route = 'faq_review_hit' if review_only else 'faq_hit'
            return {"answer": answer, "citations": citations, "route": route,
                    "faq_key": hit.row['canonical_key'],
                    "answered_question": (json.loads(hit.row['conditions_json']).get('original_question', message)
                                          if hit.row['validation_version'] == 3 else message),
                    "units": [{"intent": hit.row["intent"], "route": route,
                               "status": hit.row['status'], "faq_key": hit.row["canonical_key"][:12]}],
                    "decision": decision, "warnings": [warning] if review_only else [],
                    "writer": {"called": False, "applied": False},
                    "mode": self.mode, "source_fingerprint": self.data.fingerprint[:12]}
        if decision["source"] == "out_of_scope":
            return {**self._simple("Mình chỉ hỗ trợ thông tin và tư vấn xe trong "
                                   "catalog P-148. Bạn muốn hỏi về mẫu xe nào?",
                                   "out_of_scope", decision),
                    "writer": {"called": False, "applied": False}}
        if decision.get("execution") == "evidence_executor":
            return self._execute_frame(message, parsed, decision)
        if decision["source"] == "planner_clarify":
            return self._simple(decision["query_frame"]["clarification_question"],
                                "clarify", decision)
        if decision["source"] == "planner_unsupported":
            return self._simple("Mình chưa thể xử lý chắc chắn toàn bộ điều kiện trong "
                                "câu hỏi này. Bạn hỏi riêng từng điều kiện hoặc nói rõ "
                                "mẫu xe và mức cần so sánh nhé.", "needs_info", decision)
        if decision["source"] == "unresolved":
            return {"answer": "Mình chưa xác định được bạn muốn hỏi gì; bạn nói rõ hơn được không?",
                    "citations": [], "route": "jev_uncertain", "decision": decision,
                    "mode": self.mode}
        if decision['source'] == 'typed_session_turn' or decision.get('execution') == 'session':
            return self._session_answer(message, parsed, decision)
        if self.mode == 'offline':
            return self._answer_from_labels(message, parsed, decision)
        return self._unplanned_answer(message, parsed, decision)

    def _unplanned_answer(self, message, parsed, decision):
        return self._simple('Kế hoạch chưa hợp lệ; chưa thể trả đáp án có kiểm chứng.',
                            'needs_info', decision)

    def _session_answer(self, message, slots, decision):
        if decision.get('message_type') == 'greeting':
            return self._simple('Xin chào! Bạn muốn hỏi thông tin xe hay muốn mình gợi ý xe?',
                                'greeting', decision)
        frame = decision.get('query_frame') or {}
        confirmed = {c['field']: c['value'] for u in frame.get('question_units', []) for c in u['conditions']}
        for field, slot in [('monthly_income', 'monthly_income_vnd'), ('down_payment', 'down_payment_vnd'),
                            ('monthly_payment_limit', 'monthly_payment_limit_vnd')]:
            if field in confirmed:
                slots[slot] = confirmed[field]
        details = []
        for slot, label in [('student', 'bạn là học sinh'), ('university_student', 'bạn là sinh viên'),
                            ('delivery_rider', 'bạn làm công việc giao hàng')]:
            if slots.get(slot):
                self.profile[slot] = True
                details.append(label)
        for slot, label, unit in [('age_years', 'tuổi', 'tuổi'), ('monthly_income_vnd', 'thu nhập', 'VNĐ/tháng'),
                                 ('down_payment_vnd', 'tiền trả trước', 'VNĐ'),
                                 ('monthly_payment_limit_vnd', 'mức góp tối đa', 'VNĐ/tháng')]:
            if slots.get(slot) is not None:
                self.profile[slot] = slots[slot]
                details.append(f'{label} {slots[slot]:,} {unit}')
        if slots.get('explicit_vehicles'):
            self.current_vehicles = list(slots['explicit_vehicles'])
            self.current_vehicle = self.current_vehicles[0] if len(self.current_vehicles) == 1 else None
        next_question = ' Bạn muốn mua trả thẳng hay trả góp?' if slots.get('monthly_income_vnd') is not None else ''
        return self._simple('Mình đã ghi nhận trong phiên: ' + ', '.join(details) + '.' + next_question,
                            'session_only', decision)

    def _simple(self, answer: str, route: str, decision: dict) -> dict:
        return {"answer": answer, "citations": [], "route": route,
                "decision": decision, "mode": self.mode}

    def _installment(self, parsed):
        self.purchase_method = "installment"
        if re.search(r"(?<![\w])(?:[-−–]|am\b)\s*\d", parsed["normalized_message"]):
            return self._simple("Số âm chưa rõ nghĩa; bạn xác nhận lại tiền hoặc kỳ hạn nhé?", "clarify",
                                {"source": "installment_guard", "intents": []})
        if parsed.get("explicit_vehicles"):
            self.current_vehicles = list(parsed["explicit_vehicles"])
            self.current_vehicle = self.current_vehicles[0] if len(self.current_vehicles) == 1 else None
        for key in ("monthly_income_vnd", "down_payment_vnd", "monthly_payment_limit_vnd", "term_months"):
            if parsed.get(key) is not None:
                self.profile[key] = parsed[key]
        items, status = installment_advice(self.data, self.current_vehicle, self.profile, parsed.get("location"))
        answer, citations = render(items)
        return {"answer": answer, "citations": citations,
                "route": "computed" if status == "grounded" else "needs_info" if status == "needs_info" else "no_evidence",
                "decision": {"source": "installment_policy", "intents": ["installment"], "status": status},
                "writer": {"called": False, "applied": False}, "mode": self.mode}

    def _source_answer(self, message, slots, decision):
        selection = decision['source_selection']
        if selection['status'] == 'out_of_scope' and vehicle_domain_signal(message, slots):
            selection = {**selection, 'status': 'none', 'selected_ids': [],
                         'price_query': None, 'tool_requests': []}
            decision['source_selection'] = selection
            decision['selected_evidence'] = []
            decision['source_recovery_by_code'] = {'status': 'none',
                'reason': 'vehicle_question_not_out_of_scope'}
        if (selection['status'] in {'related_only', 'none', 'out_of_scope'} and
                vehicle_domain_signal(message, slots) and not decision.get('source_error') and
                not selection.get('tool_requests') and
                (decision.get('intent_decision') or {}).get('intent') == 'vehicle_info'):
            from source_answers import exact_vehicle_property
            recovered = exact_vehicle_property(self.data, slots)
            if recovered:
                decision['source_recovery_by_code'] = {'status': 'direct',
                                                       'reason': 'exact_vehicle_property',
                                                       'selected_id': recovered['id']}
                selection = {**selection, 'status': 'direct',
                             'selected_ids': [recovered['id']],
                             'price_query': None, 'tool_requests': []}
                decision['selected_evidence'] = [recovered]
                decision['source_selection'] = selection
        if (selection['status'] == 'none' and vehicle_domain_signal(message, slots)
                and not decision.get('source_error') and not selection.get('tool_requests')):
            from source_answers import related_document_items
            pool = evidence_pool(self.data)
            entity = (slots.get('explicit_vehicles') or [None])[0]
            ranked_ids = ['document:' + row['id'] for row in
                          self.data.related(message, entity, limit=12)]
            by_id = {row['id']: row for row in pool if row['field'] == 'document'}
            ranked = [by_id[id_] for id_ in ranked_ids if id_ in by_id]
            related = related_document_items(message, ranked, corpus=pool)
            if related:
                chosen = {item['id'] for item in related}
                records = [row for row in ranked if row['id'] in chosen]
                selection = {**selection, 'status': 'related_only',
                             'selected_ids': [row['id'] for row in records]}
                decision['source_selection'] = selection
                decision['selected_evidence'] = records
                decision['source_recovery_by_code'] = {
                    'status': 'related_only', 'reason': 'matching_background_document'}
        from source_answers import validate_scope
        selection, scope_check = validate_scope(selection, decision['selected_evidence'], self.data, slots)
        decision['source_selection'] = selection
        decision['source_scope_validation'] = scope_check
        intent = (decision.get('intent_decision') or {}).get('intent')
        recommend_words = re.search(
            r'goi y|nen (?:mua|chon|xem)|xe nao|xe.{0,30}\bnao\b|lua chon|phu hop|muon xe|can xe|mua xe',
            slots.get('normalized_message', ''))
        is_comparison = re.search(r'so sanh|\bhay\b.{0,45}\bhon\b|\b(?:re|dat) hon\b|khac.*the nao',
                                  slots.get('normalized_message', ''))
        if (intent == 'recommend_vehicle' and recommend_words and not is_comparison and
                slots.get('attribute') != 'colors' and
                selection['status'] in {'direct', 'related_only', 'uncertain'} and
                not decision.get('source_error') and not scope_check['mismatches']):
            partial = self._student_recommendation(message, slots, decision)
            if partial is not None:
                return partial
        qualitative = not re.search(
            r'\d|bao nhieu|gia|chi phi|tien|muc tiet kiem|phan tram',
            slots.get('normalized_message', ''))
        if (selection['status'] in {'related_only', 'none'} and
                not decision.get('source_error') and
                intent == 'compare_with_gasoline' and qualitative and
                not slots.get('explicit_vehicles') and
                callable(getattr(self.writer, 'general_comparison', None))):
            try:
                general = self.writer.general_comparison(message)
                if general and not self.data.vehicles_in(general):
                    return {'answer': 'Kiến thức chung, chưa được dữ liệu P-148 kiểm chứng: ' + general,
                            'citations': [], 'source_details': [], 'decision': decision,
                            'route': 'general_unverified', 'mode': self.mode,
                            'writer': {'called': True, 'applied': True,
                                       'acceptance': 'unverified_general'},
                            'faq_save': {'saved': False,
                                         'reason': 'unverified_general_knowledge'}}
            except (ProviderError, ValueError, KeyError, TypeError, TimeoutError):
                pass
        if selection['status'] == 'related_only' and not decision.get('source_error'):
            from source_answers import classify_related
            relation, reason = classify_related(decision['selected_evidence'], slots, scope_check)
            selection['status'] = relation
            decision['source_relevance'] = {'status': relation, 'reason': reason}
            if relation == 'irrelevant' and vehicle_domain_signal(message, slots):
                selection['status'] = 'none'
                selection['selected_ids'] = []
                decision['selected_evidence'] = []
                decision['source_recovery_by_code'] = {'status': 'none',
                    'reason': 'wrong_selected_sources_are_not_question_scope'}
        items = source_items(selection, decision['selected_evidence'])
        if selection['status'] == 'direct':
            from source_answers import (computed_price_items, computed_capacity_items,
                                        computed_color_budget_items)
            computed = (computed_price_items(decision['selected_evidence'], slots, self.data)
                        or computed_capacity_items(decision['selected_evidence'], slots)
                        or computed_color_budget_items(
                            decision['selected_evidence'], slots, message, self.data))
            if computed:
                items = computed
        # Related documents are not evidence for the requested fact. Keep them
        # labelled as background when they match the requested topic.
        related_documents = []
        if selection['status'] in {'related_only', 'uncertain'} and not scope_check['mismatches']:
            from source_answers import related_document_items
            related_documents = related_document_items(
                message, decision['selected_evidence'], corpus=evidence_pool(self.data))
        if selection['status'] == 'related_only':
            related_facts = [row for row in decision['selected_evidence']
                             if row['field'] != 'document'][:6]
            items = [{'text': 'Nguồn đã chọn chưa đủ để kết luận trực tiếp điều bạn hỏi. Thông tin liên quan:',
                      'sources': []}] + [
                {'text': row['text'], 'sources': row['sources']} for row in related_facts]
            items.extend(related_documents[:max(0, 6-len(related_facts))])
            if not related_facts and not related_documents:
                items = [{'text': 'Dữ liệu hiện có chưa đủ để trả lời trực tiếp câu hỏi này.',
                          'sources': []}]
        elif selection['status'] == 'uncertain':
            related_facts = [row for row in decision['selected_evidence']
                             if row['field'] != 'document'][:6]
            items = [{'text': 'Nguồn đã chọn chưa xác nhận đầy đủ điều bạn hỏi. Thông tin catalog liên quan:',
                      'sources': []}] + [
                {'text': row['text'], 'sources': row['sources']} for row in related_facts]
            items.extend(related_documents[:max(0, 6-len(related_facts))])
            if not related_facts and not related_documents:
                items = [{'text': 'Nguồn đã chọn chưa xác nhận được điều bạn hỏi. Mình cần kiểm thêm dữ liệu trước khi kết luận.',
                          'sources': []}]
        elif selection['status'] == 'irrelevant':
            items = [{'text': 'Nguồn đã chọn không khớp xe hoặc thuộc tính bạn hỏi. Mình chưa có chứng cứ để trả lời.',
                      'sources': []}]
        if (selection['status'] in {'related_only', 'uncertain'} and
                slots.get('price_context') == 'on_road'):
            price_rows = [row for row in decision['selected_evidence']
                          if row['field'] == 'price_vnd'][:4]
            items = [{'text': 'Data P-148 chưa xác nhận giá lăn bánh và các phí tại địa phương; '
                              'giá catalog sau đây không phải giá lăn bánh.',
                      'sources': []}] + [
                {'text': row['text'], 'sources': row['sources']} for row in price_rows]
        elif (selection['status'] in {'related_only', 'uncertain'} and
              slots.get('location') and
              any(row['field'] == 'price_vnd' for row in decision['selected_evidence'])):
            price_rows = [row for row in decision['selected_evidence']
                          if row['field'] == 'price_vnd'][:4]
            items = [{'text': f"Data P-148 chưa xác nhận giá tại {slots['location']}; "
                              'các mức sau chỉ là giá catalog chung.',
                      'sources': []}] + [
                {'text': row['text'], 'sources': row['sources']} for row in price_rows]
        if decision.get('source_error'):
            items = [{'text': 'Bước AI chọn chứng cứ chưa hoàn tất; chưa thể xác minh đáp án cho câu hỏi này.',
                      'sources': []}]
        rows = decision['selected_evidence']
        field = rows[0]['field'] if len(rows) == 1 else None
        intent = {'price_vnd': 'price', 'range_km': 'range', 'charging_hours': 'charging'}.get(field, 'spec')
        public_question = (canonical(intent, self.data.by_id[rows[0]['entity_id']]['name'], message, slots)
                           if len(rows) == 1 and field in {'price_vnd', 'range_km', 'charging_hours'}
                           and selection['status'] == 'direct' and not selection['price_query'] else None)
        writer = {'called': False, 'applied': False}
        if ((selection['status'] == 'direct' or related_documents) and items and
                callable(getattr(self.writer, 'compose_grounded', None))):
            expected = [{'id': f'item-{i}', 'text': p['text']} for i, p in enumerate(items)]
            try:
                writer['called'] = True
                natural = callable(getattr(self.writer, 'verify_rewrite', None))
                target_question = (self.revision_context or {}).get('question', message)
                scoped_question = (slots.get('resolved_question', target_question)
                                   if target_question == message else target_question)
                from verified_cache import public_request
                request = {'question': scoped_question, 'raw_question': target_question,
                    'revision_feedback': message if self.revision_context else None,
                    'selected_evidence': decision['selected_evidence'],
                    'answer_parts': expected, 'canonical_reference': public_question,
                    'natural_rewrite': natural, 'concise': natural,
                    'answer_status': selection['status'],
                    'canonical_allowed': public_request(target_question, parse_message(target_question, self.data))
                        and selection['status'] == 'direct'}
                response = self.writer.compose_grounded(request)
                proposal = parse_proposal(response['proposal'])
                if natural:
                    from natural_writer import apply
                    items, accepted = apply(self.writer, response, request, items, self.data)
                    writer.update(accepted)
                elif proposal['answer_parts'] != expected or proposal['canonical_question'] != public_question:
                    raise ValueError('source writer changed verified evidence')
                else:
                    writer.update(applied=True, acceptance='validated', canonical_question=public_question,
                              usage=response.get('usage', {}))
            except (ProviderError, ValueError, KeyError, TypeError, TimeoutError) as exc:
                writer.update(acceptance='rejected', reason=str(exc), fallback='source_evidence')
                # The code-built items are already derived from verified facts.
                # A rejected rewrite must not erase a checked comparison.
        answer, citations = render(items)
        cache_question = (self.revision_context or {}).get('question', message)
        if cache_question == message:
            cache_question = slots.get('resolved_question', cache_question)
        cache_slots = parse_message(cache_question, self.data, self.current_vehicles)
        contextual_feedback = (decision.get('source_feedback', {}).get('assessment', {}).get('refers_to_answer')
                               and not self.revision_context)
        faq_save = ({'saved': False, 'reason': 'source_condition_mismatch'} if scope_check['mismatches'] else
                    {'saved': False, 'reason': 'feedback_context_dependent'} if contextual_feedback else
                    {'saved': False, 'reason': 'revision_changes_request'}
                    if (self.revision_context or {}).get('changes_request') else
                    save_answer(self.store, self.data, cache_question, cache_slots, selection,
                                rows, items, writer, (self.revision_context or {}).get('replaces_key')))
        self.faq_candidate = None
        if faq_save.get('saved'):
            self.revision_context = None
        return {'answer': answer, 'citations': citations, 'decision': decision, 'writer': writer,
                'route': 'source_lookup' if selection['status'] == 'direct' else selection['status'],
                'units': [{'status': selection['status'], 'route': 'ai_source_selection'}],
                'faq_save': faq_save,
                'source_details': ([{'id': row['id'], 'text': row['text'],
                                     'sources': row['sources']}
                                    for row in decision['selected_evidence']]
                                   if selection['status'] == 'direct' else []),
                'answered_question': cache_question,
                'mode': self.mode, 'source_fingerprint': self.data.fingerprint[:12]}

    def _student_recommendation(self, message, slots, decision):
        """Use selected entities and current catalog facts for a conditional shortlist."""
        selected = decision['selected_evidence']
        entities = list(dict.fromkeys(row['entity_id'] for row in selected
                                      if row.get('entity_id') in self.data.by_id))
        if not entities:
            return None
        from source_answers import evidence_pool
        rows = [row for row in evidence_pool(self.data)
                if row.get('entity_id') in entities and row['field'] != 'document']
        by_entity = {}
        for row in rows:
            by_entity.setdefault(row['entity_id'], {}).setdefault(row['field'], []).append(row)
        candidates = []
        for entity in entities:
            fields = by_entity.get(entity, {})
            name = fields.get('catalog', [])[:1]
            price = [row for row in fields.get('price_vnd', [])
                     if row['id'] == f'catalog:{entity}:price_vnd'][:1]
            if not name or not price:
                continue
            budget = slots.get('budget_vnd')
            if budget is not None and price[0]['number'] > budget:
                continue
            ranges = fields.get('range_km', [])
            daily = slots.get('daily_km')
            if daily is not None:
                ranges = [row for row in ranges if row.get('number') is not None
                          and row['number'] >= daily]
                if not ranges:
                    continue
            ranges.sort(key=lambda row: (row['number'], row['id']))
            payload = fields.get('payload_kg', [])[:1]
            required_load = slots.get('payload_requirement_kg')
            if required_load is not None and (not payload or
                    payload[0].get('number') is None or payload[0]['number'] < required_load):
                continue
            license_rows = fields.get('license_requirement', [])[:1]
            ask_no_licence = bool(re.search(r'khong can bang lai|khong can bang|chua co bang',
                                            slots.get('normalized_message', '')))
            if ask_no_licence and (not license_rows or
                    self.data.by_id[entity]['license_requirement'].get('value') != 'not_required'):
                continue
            feature = slots.get('feature')
            if feature and (self.data.by_id[entity].get('features', {})
                            .get(feature, {}).get('status') != 'supported'):
                continue
            feature_rows = fields.get('feature:' + feature, [])[:1] if feature else []
            attribute = slots.get('attribute')
            attribute_rows = ([row for row in selected
                               if row.get('entity_id') == entity and
                               row.get('field') == attribute][:1]
                              if attribute else [])
            fact_rows = name + price
            if daily is not None and ranges:
                fact_rows += ranges[:1]
            if required_load is not None:
                fact_rows += payload
            if ask_no_licence:
                fact_rows += license_rows
            if feature_rows:
                fact_rows += feature_rows
            if attribute_rows and not (attribute == 'payload_kg' and required_load is not None):
                fact_rows += attribute_rows
            candidates.append(fact_rows)
        candidates = candidates[:3]
        if not candidates:
            return None
        used = [row for fact_rows in candidates for row in fact_rows]
        facts = []
        for fact_rows in candidates:
            sources = list({source['source_id']: source for row in fact_rows
                            for source in row['sources']}.values())
            name = self.data.by_id[fact_rows[0]['entity_id']]['name']
            details = [row['text'].split(': ', 1)[-1].rstrip('. ')
                       for row in fact_rows if row['field'] != 'catalog']
            if slots.get('payload_requirement_kg') is not None:
                details.append('cần kiểm tổng khối lượng người, hàng và phụ kiện; '
                               'chưa thể kết luận phù hợp chỉ từ tải trọng công bố')
            facts.append({'text': f"{name}: " + '; '.join(details) + '.',
                          'sources': sources})
        writer = {'called': False, 'applied': False}
        if (callable(getattr(self.writer, 'compose_grounded', None)) and
                callable(getattr(self.writer, 'verify_rewrite', None))):
            try:
                writer['called'] = True
                request = {'question': slots.get('resolved_question', message),
                           'raw_question': message, 'selected_evidence': used,
                           'answer_parts': [{'id': f'item-{i}', 'text': part['text']}
                                            for i, part in enumerate(facts)],
                           'canonical_reference': None, 'canonical_allowed': False,
                           'natural_rewrite': True, 'concise': True,
                           'answer_status': 'related_only'}
                from natural_writer import apply
                response = self.writer.compose_grounded(request)
                facts, accepted = apply(self.writer, response, request, facts, self.data)
                writer.update(accepted)
            except (ProviderError, ValueError, KeyError, TypeError, TimeoutError) as exc:
                writer.update(acceptance='rejected', reason=str(exc), fallback='selected_catalog_facts')
        missing = []
        if (slots.get('student') or re.search(r'\bhoc sinh\b', slots.get('normalized_message', ''))) and slots.get('age_years') is None:
            missing.append('tuổi')
        if slots.get('budget_vnd') is None:
            missing.append('ngân sách')
        if slots.get('daily_km') is None:
            missing.append('quãng đường đi mỗi ngày')
        followup = ('Cho mình biết thêm ' + ', '.join(missing) + ' để lọc sát nhu cầu hơn.'
                    if missing else 'Các mốc km là mức công bố; hãy kiểm quãng đường thực tế và điều kiện sử dụng trước khi chọn.')
        if slots.get('attribute') == 'seat_height_mm':
            followup += ' Chiều cao yên không tự chứng minh vừa chân; nên thử ngồi trực tiếp.'
        elif slots.get('attribute') == 'storage_liters':
            followup += ' Số lít cốp không chứng minh vừa đúng cặp hoặc thùng hàng của bạn.'
        items = ([{'text': 'Các mẫu có dữ liệu phù hợp điều kiện đã nêu để tham khảo:',
                   'sources': []}] + facts + [{'text': followup, 'sources': []}])
        answer, citations = render(items)
        return {'answer': answer, 'citations': citations, 'decision': decision,
                'writer': writer, 'route': 'related_only',
                'units': [{'status': 'related_only', 'route': 'ai_source_selection'}],
                'faq_save': {'saved': False, 'reason': 'contextual_recommendation'},
                'source_details': [{'id': row['id'], 'text': row['text'], 'sources': row['sources']}
                                   for row in used],
                'answered_question': slots.get('resolved_question', message),
                'mode': self.mode, 'source_fingerprint': self.data.fingerprint[:12]}

    def _tool_answer(self, message, slots, decision):
        self.faq_candidate = None
        refs = decision['tool_input_refs']
        requests = decision['tool_requests']
        results = [execute_tool(self.data, req, refs) for req in requests]
        before = {v['field']: v['value'] for v in self.tool_inputs.values()}
        used = {ref for req in requests for ref in req['arguments'].values()}
        if requests:
            self.tool_inputs = {ref: deepcopy(refs[ref]) for ref in used}
        changes = {v['field']: {'previous': before.get(v['field']), 'current': v['value']}
                   for v in self.tool_inputs.values() if before.get(v['field']) != v['value']}
        parts = tool_parts(results)
        if decision.get('selected_evidence'):
            parts.extend(source_items(decision['source_selection'], decision['selected_evidence']))
        if (slots.get('down_payment_vnd') is not None and
                len(slots.get('explicit_vehicles') or []) == 1 and
                re.search(r'phan con lai|con lai bao nhieu|con bao nhieu',
                          slots.get('normalized_message', ''))):
            entity = slots['explicit_vehicles'][0]
            price = next((row for row in evidence_pool(self.data)
                          if row['id'] == f'catalog:{entity}:price_vnd'), None)
            if price and isinstance(price.get('number'), (int, float)):
                remainder = price['number'] - slots['down_payment_vnd']
                if remainder >= 0:
                    parts = [part for part in parts if part['text'] != price['text']]
                    parts.insert(0, {'text':
                        f"Giá mua kèm pin của {self.data.by_id[entity]['name']} "
                        f"là {price['number']:,.0f} VNĐ; trả trước "
                        f"{slots['down_payment_vnd']:,.0f} VNĐ thì tiền gốc còn lại "
                        f"{remainder:,.0f} VNĐ. Đây chưa phải tổng tiền trả góp "
                        'vì chưa tính lãi và phí.', 'sources': price['sources']})
        seen_part_texts = set()
        parts = [part for part in parts if not (
            part['text'] in seen_part_texts or seen_part_texts.add(part['text']))]
        if not requests:
            facts = []
            for vid in slots.get('explicit_vehicles', []):
                projection(self.data, self.data.by_id[vid], facts)
            parts = [{'text': f['text'], 'sources': f['sources']} for f in facts]
            parts.append({'text': 'Kế hoạch tool chưa hợp lệ; chỉ cung cấp phần catalog đã kiểm, chưa tính kết quả.', 'sources': []})
        review = {'called': False, 'applied': False}
        if callable(getattr(self.writer, 'assess_tools', None)):
            for attempt in range(2):
                try:
                    response = self.writer.assess_tools({'question': message, 'tool_results': results,
                        'validation_error': review.get('reason')})
                    assessments = response['assessment']
                    expected = [{'request_id': r['request_id'], 'status': r['status']} for r in results]
                    if assessments != expected:
                        raise ValueError('tool review status/ID mismatch')
                    review = {'called': True, 'applied': True, 'attempts': attempt + 1,
                              'assessment': assessments, 'usage': response.get('usage', {})}
                    break
                except (ProviderError, ValueError, KeyError, TypeError, TimeoutError) as exc:
                    review = {'called': True, 'applied': False, 'attempts': attempt + 1,
                              'reason': str(exc), 'fallback': 'verified_catalog_and_tool'}
        writer = {'called': False, 'applied': False}
        if callable(getattr(self.writer, 'compose_grounded', None)):
            expected = [{'id': f'item-{i}', 'text': p['text']} for i, p in enumerate(parts)]
            try:
                writer['called'] = True
                natural = callable(getattr(self.writer, 'verify_rewrite', None))
                from verified_cache import public_request
                target_question = (self.revision_context or {}).get('question', message)
                scoped_question = (slots.get('resolved_question', target_question)
                                   if target_question == message else target_question)
                request = {'question': scoped_question, 'raw_question': target_question,
                    'revision_feedback': message if self.revision_context else None,
                    'tool_results': results, 'selected_evidence': decision.get('selected_evidence', []),
                    'answer_parts': expected, 'canonical_reference': None, 'natural_rewrite': natural,
                    'answer_status': 'tool', 'canonical_allowed': public_request(target_question,
                        parse_message(target_question, self.data)) and all(r['status'] == 'ok' for r in results)}
                response = self.writer.compose_grounded(request)
                proposal = parse_proposal(response['proposal'])
                if natural:
                    from natural_writer import apply
                    parts, accepted = apply(self.writer, response, request, parts, self.data)
                    writer.update(accepted)
                elif proposal['answer_parts'] != expected or proposal['canonical_question'] is not None:
                    raise ValueError('tool writer must preserve every verified part')
                else:
                    writer.update(applied=True, acceptance='validated', usage=response.get('usage', {}))
            except (ProviderError, ValueError, KeyError, TypeError, TimeoutError) as exc:
                writer.update(acceptance='rejected', reason=str(exc), fallback='code_evidence')
        answer, citations = render(parts)
        extra = None
        if decision.get('query_frame'):
            extra = self._execute_frame(message, slots, {**decision, 'source': 'query_frame',
                                                        'execution': 'evidence_executor'})
            self.faq_candidate = None
            answer += '\n' + extra['answer']
            citations.extend(c for c in extra['citations'] if c not in citations)
        ids = slots.get('explicit_vehicles', [])
        if ids:
            self.current_vehicles = list(ids)
            self.current_vehicle = ids[0] if len(ids) == 1 else None
        self.last_outcome = {'operation': 'tool', 'question': message, 'tool_requests': requests,
                             'answer': answer, 'citations': citations,
                             'statuses': [r['status'] for r in results]}
        faq_save = {'saved': False, 'reason': 'tool_scenario_not_public_faq'}
        contextual_feedback = (decision.get('source_feedback', {}).get('assessment', {}).get('refers_to_answer')
                               and not self.revision_context)
        if (decision.get('source_selection') and extra is None and not contextual_feedback
                and not (self.revision_context or {}).get('changes_request')):
            cache_question = (self.revision_context or {}).get('question', message)
            if cache_question == message:
                cache_question = slots.get('resolved_question', cache_question)
            cache_slots = parse_message(cache_question, self.data, self.current_vehicles)
            faq_save = save_answer(self.store, self.data, cache_question, cache_slots,
                decision['source_selection'], decision.get('selected_evidence', []), parts, writer,
                (self.revision_context or {}).get('replaces_key'),
                {'requests': requests, 'refs': {k: refs[k] for k in used}, 'results': results})
            if faq_save.get('saved'):
                self.revision_context = None
        return {'answer': answer, 'citations': citations, 'route': 'tool_answer',
                'decision': decision, 'tool_requests': requests, 'tool_results': results,
                'input_changes': changes, 'evidence_review': review, 'writer': writer,
                'answered_question': locals().get('cache_question', message),
                'catalog_answer': extra, 'units': [{'route': r['tool_name'], 'status': r['status']}
                                                 for r in results],
                'faq_save': faq_save,
                'mode': self.mode, 'source_fingerprint': self.data.fingerprint[:12]}

    def _execute_frame(self, message, slots, decision):
        if slots.get('price_context') == 'installment':
            self.purchase_method = 'installment'
            for key in ('monthly_income_vnd', 'down_payment_vnd', 'monthly_payment_limit_vnd', 'term_months'):
                if slots.get(key) is not None:
                    self.profile[key] = slots[key]
            if slots.get('explicit_vehicles'):
                self.current_vehicles = list(slots['explicit_vehicles'])
                self.current_vehicle = self.current_vehicles[0] if len(self.current_vehicles) == 1 else None
        if self._next_step_requested and decision['query_frame']['operation'] == 'recommend':
            return self._recommendation_next_steps(decision)
        if decision['query_frame']['operation'] == 'recommend' and (
                self.recommendation_active and not slots.get('explicit_vehicles')):
            for name, saved in self.recommendation_constraints.items():
                if slots.get(name) in (None, 'unspecified', []):
                    slots = {**slots, name: saved}
        slots = {**slots, "session_budget_vnd": self.profile["budget_vnd"],
                 "session_profile": deepcopy(self.profile),
                 "session_budget_operator": self.profile.get("budget_operator", "<="),
                 "session_recommendation_ids": self.recommendation_constraints.get('entity_ids', [])}
        bundles = EvidenceExecutor(self.data).execute(decision["query_frame"], message, slots)
        if callable(getattr(self.writer, 'assess_evidence', None)):
            review = self._review_answer(message, slots, decision, bundles, allow_direct=True)
            if review.get('route') != 'review_direct':
                return review
            review_trace = review['evidence_review']
        else:
            review_trace = {'called': False, 'reason': 'provider_interface_or_needs_info'}
        items, units, evidence = [], [], []
        for index, bundle in enumerate(bundles):
            planned_unit = decision["query_frame"]["question_units"][index]
            if planned_unit['operation'] in {'minimum', 'maximum'} and bundle['facts']:
                direction = 'thấp nhất' if planned_unit['operation'] == 'minimum' else 'cao nhất'
                items.append({'text': f'Giá {direction} trong phạm vi các mẫu có giá đúng điều kiện đã xác minh '
                                     'trong dữ liệu (không phải toàn thị trường); các mẫu đồng giá được giữ:',
                              'sources': []})
            if planned_unit["negated"] and planned_unit["operation"] in {"list", "recommend"}:
                continue
            if planned_unit["operation"] == "recommend":
                self.recommendation_active = True
                # The QueryFrame path bypasses the legacy profile updater.
                # Retain typed session facts without turning them into fit claims.
                for name in ('student', 'university_student', 'delivery_rider'):
                    if slots.get(name):
                        self.profile[name] = True
                if slots.get('age_years') is not None:
                    self.profile['age_years'] = slots['age_years']
                for name in ("monthly_income_vnd", "down_payment_vnd", "monthly_payment_limit_vnd", "daily_km"):
                    if slots.get(name) is not None:
                        self.profile[name] = slots[name]
                ceiling, comparison, error = purchase_ceiling(slots, planned_unit["conditions"])
                if error is None:
                    self.profile["budget_vnd"] = ceiling
                    self.profile["budget_operator"] = comparison
                    previous_ids = self.recommendation_constraints.get('entity_ids', [])
                    self.recommendation_constraints = {k: slots[k] for k in
                        ('location', 'battery_count', 'price_type', 'price_context')
                        if slots.get(k) not in (None, 'unspecified')}
                    self.recommendation_constraints['entity_ids'] = (
                        list(planned_unit['entity_ids']) or previous_ids)
                self.last_recommendations = list(dict.fromkeys(f["entity_id"] for f in bundle["facts"]))
                if bundle['facts']:
                    items.append({"text": "Lựa chọn theo giá mua gồm pin; chưa đánh giá phù hợp quãng đường hoặc nhu cầu khác.",
                                  "sources": []})
            labels = frame_labels({"question_units": [planned_unit]}, slots)["intents"]
            units.append({"status": bundle["status"], "route": "source_lookup",
                          "operation": planned_unit["operation"],
                          "intent": labels[0] if labels else "other"})
            for fact in bundle["facts"]:
                part_id = f"item-{len(items)}"
                items.append({"text": fact["text"], "sources": [self.data.cite(fact["source_id"])]})
                evidence.append({"id": part_id, "text": fact["text"], "source_ids": [fact["source_id"]]})
            items.extend({"text": reason, "sources": []} for reason in bundle["missing"])
        writer_state = {"called": False, "applied": False}
        if self.mode == "live" and callable(getattr(self.writer, "compose_grounded", None)):
            try:
                request = writer_request(decision["query_frame"], bundles,
                                         [{"id": f"item-{i}", "text": item["text"]}
                                          for i, item in enumerate(items)])
                request["canonical_reference"] = canonical_reference(decision["query_frame"], bundles,
                                                                     self.data, message)
                writer_state["called"] = True
                response = self.writer.compose_grounded(request)
                proposal = parse_proposal(response["proposal"])
                writer_state.update({"proposal": proposal, "usage": response.get("usage") or {}})
                accepted, question = validate_grounded(proposal, decision["query_frame"], bundles,
                                                       items, self.data, message)
                items = accepted
                writer_state.update({"applied": True, "acceptance": "validated",
                                     "canonical_question": question})
            except (ProviderError, ValueError, KeyError, TypeError) as exc:
                writer_state["error"] = type(exc).__name__
                writer_state["reason"] = str(exc) if isinstance(exc, ValueError) else "provider_or_shape_error"
                writer_state["acceptance"] = "rejected"
                writer_state["fallback"] = "code_evidence"
        if slots.get("explicit_vehicles"):
            self.current_vehicles = list(slots["explicit_vehicles"])
            if decision["query_frame"]["operation"] == "list":
                self.current_vehicles = list(dict.fromkeys(fact["entity_id"] for bundle in bundles
                                                           for fact in bundle["facts"])) or self.current_vehicles
            self.current_vehicle = self.current_vehicles[0] if len(self.current_vehicles) == 1 else None
        intent = units[0]["intent"] if len(units) == 1 else "other"
        conditions, _ = conditions_for(intent, slots, message, self.data, key_for)
        save_args = dict(frame=decision['query_frame'], bundles=bundles, items=items,
                         writer=writer_state, slots=slots, message=message, intent=intent,
                         conditions=conditions, pending=self._pending_followup)
        faq_save = save_public(self.store, self.data, **save_args)
        if faq_save['reason'] == 'awaiting_feedback':
            # No SQLite or FAQ JSON write here. Capture the exact displayed evidence.
            self.faq_candidate = {'args': deepcopy(save_args), 'message': message,
                                  'key': faq_save['key'], 'created_at': time.monotonic(),
                                  'replaces_key': (self.revision_context or {}).get('replaces_key'),
                                  'fingerprint': self.data.fingerprint}
        answer, citations = render(items)
        presentation = present_catalog(decision['query_frame'], bundles, items, message, render)
        if presentation:
            answer, citations, presentation = presentation
        route = "multi" if len(bundles) > 1 else (
            "needs_info" if bundles[0]["status"] == "needs_info" else
            "no_evidence" if slots.get('price_context') == 'installment' and bundles[0]['status'] == 'no_evidence' else
            "computed" if decision["query_frame"]["question_units"][0]["operation"] == "recommend" else "source_lookup")
        return {"answer": answer, "citations": citations, "route": route,
                "units": units, "evidence_bundles": bundles, "decision": decision,
                "writer": writer_state, "faq_save": faq_save, "mode": self.mode,
                "evidence_review": review_trace,
                **({'presentation': presentation} if presentation else {}),
                "source_fingerprint": self.data.fingerprint[:12]}

    def _review_answer(self, message, slots, decision, bundles, allow_direct=False):
        query = message
        if explanation_followup(slots, self.last_outcome):
            query += ' ' + self.last_outcome.get('question', '')
        ids = slots.get('vehicles', [])
        candidates = self.data.related(query, ids[0] if len(ids) == 1 else None, limit=12)
        # Keep complete source paragraphs. Oversized rows are excluded, not cut.
        candidates = [r for r in candidates if len(r['text']) <= 8000]
        assessment = {'units': [{'status': 'needs_info' if b['status'] == 'needs_info' else 'none',
                                 'related_ids': []} for b in bundles]}
        trace = {'called': False, 'applied': False, 'candidate_ids': [r['id'] for r in candidates]}
        if self.mode == 'live' and callable(getattr(self.writer, 'assess_evidence', None)):
            trace['called'] = True
            try:
                request = review_request(message, self._session_view(), decision.get('query_frame') or
                                         decision.get('rejected_query_frame'), bundles, candidates)
                response = self.writer.assess_evidence(request)
                assessment = validate_review(response['assessment'], bundles, candidates)
                trace.update({'applied': True, 'assessment': assessment, 'usage': response.get('usage') or {}})
            except (ProviderError, ValueError, KeyError, TypeError, TimeoutError) as exc:
                trace.update({'error': type(exc).__name__, 'reason': str(exc) if isinstance(exc, ValueError)
                              else 'provider_or_shape_error'})
        else:
            trace['reason'] = 'provider_interface_unavailable'
        if allow_direct and all(u['status'] in {'direct', 'needs_info'} for u in assessment['units']):
            return {'route': 'review_direct', 'evidence_review': trace}
        items = related_items(assessment, bundles, candidates, self.data, decision.get('query_frame'))
        if not trace['applied']:
            items = [{'text': 'Chưa xác minh được đáp án trực tiếp cho câu hỏi này. '
                              'Bước AI đánh giá chứng cứ chưa hoàn tất; chưa thể chọn phần liên quan.',
                      'sources': []}]
        answer, citations = render(items)
        related = any(u['status'] == 'related_only' for u in assessment['units'])
        return {'answer': answer, 'citations': citations, 'route': 'related_only' if related else 'no_evidence',
                'decision': decision, 'evidence_bundles': bundles, 'evidence_review': trace,
                'units': [{'status': b['status'] if u['status'] in {'direct', 'needs_info'}
                          else 'no_evidence', 'relevance': u['status'], 'route': 'evidence_review'}
                          for u, b in zip(assessment['units'], bundles)],
                'writer': {'called': False, 'applied': False},
                'faq_save': {'saved': False, 'reason': 'not_direct_answer'}, 'mode': self.mode}

    def _recommendation_next_steps(self, decision):
        limits = self.recommendation_constraints
        rows = self.data.budget_prices(2**63 - 1, '<=', limits.get('location'),
                                      limits.get('entity_ids', []), limits.get('battery_count'))
        budget = self.profile['budget_vnd']
        items = [{'text': f'Với ngân sách {budget:,} đồng, lần lọc trước chưa có xe đáp ứng các điều kiện đã xác nhận.',
                  'sources': []}]
        if rows:
            row = rows[0]
            vehicle = self.data.by_id[row['vehicle_id']]
            price = row['price']
            items.append({'text': f"Giá mua gồm pin thấp nhất đã xác minh trong phạm vi đang xét là "
                                 f"{vehicle['name']}: {price['number']:,} đồng. "
                                 'Bạn có muốn đổi ngân sách để xem lựa chọn này không? '
                                 'Chưa đánh giá phù hợp quãng đường hoặc nhu cầu khác.',
                          'sources': price['sources']})
        else:
            items.append({'text': 'Chưa có giá mua gồm pin đủ nguồn trong phạm vi đang xét. '
                                 'Bạn muốn đổi mẫu xe hoặc điều kiện lọc nào?', 'sources': []})
        answer, citations = render(items)
        return {'answer': answer, 'citations': citations, 'route': 'next_steps',
                'decision': decision, 'writer': {'called': False, 'applied': False},
                'faq_save': {'saved': False, 'reason': 'session_next_steps'}, 'mode': self.mode}
