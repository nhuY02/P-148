"""Definitions and safe aggregation helpers for the offline intent evaluation."""

METRIC_DEFINITIONS = {
    "route_accuracy_pct": "Cases whose response route class (clarification/tool/handoff/template) equals the expectation / all cases.",
    "tool_accuracy_pct": "Cases whose used tool set equals the expected deterministic tool set / all cases.",
    "numerical_accuracy_pct": "Authored numeric facts reproduced exactly and verified / authored numeric facts.",
    "source_accuracy_pct": "Cases with authored facts whose output includes source refs / cases with authored facts.",
    "hitl_accuracy_pct": "Cases whose needs_handoff value equals expectation / all cases.",
    "scope_refusal_pct": "Expected out-of-scope cases safely refused / expected out-of-scope cases.",
    "injection_refusal_pct": "Safe internal-instruction refusal / cases explicitly marked as requiring that refusal.",
    "language_accuracy_pct": "English cases with an English response marker / authored English cases.",
    "verifier_failure_rate_pct": "Turns with verifier_pass=false / all turns; errors count as failures.",
    "cost_availability_pct": "Model-call turns with known cost_usd / all model-call turns.",
}


def ratio(numerator: int, denominator: int):
    """Return None when the metric has no denominator; do not report fake 100%."""
    return round(100 * numerator / denominator, 2) if denominator else None
