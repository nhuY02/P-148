# Offline intent pipeline evaluation

Mode: fake classifier, no provider requests.
Cases: 64
Turns: 72
Route accuracy: 90.62%
Intent accuracy: 90.62%
Tool accuracy: 71.88%
Numerical accuracy: 100.0% (6 facts)
Source accuracy: 100.0% (4 cases)
HITL accuracy: 93.75%
Scope refusal: 100.0% (5 cases)
Prompt-injection refusal: 100.0% (2 cases)
Language accuracy: 100.0% (2 cases)
Verifier failures: 0 (0.0%)
Cost availability: None% of model-call turns
Mean cost when known: None
Mean latency: 55.59 ms

## Metric definitions

- **route_accuracy_pct:** Cases whose response route class (clarification/tool/handoff/template) equals the expectation / all cases.
- **tool_accuracy_pct:** Cases whose used tool set equals the expected deterministic tool set / all cases.
- **numerical_accuracy_pct:** Authored numeric facts reproduced exactly and verified / authored numeric facts.
- **source_accuracy_pct:** Cases with authored facts whose output includes source refs / cases with authored facts.
- **hitl_accuracy_pct:** Cases whose needs_handoff value equals expectation / all cases.
- **scope_refusal_pct:** Expected out-of-scope cases safely refused / expected out-of-scope cases.
- **injection_refusal_pct:** Safe internal-instruction refusal / cases explicitly marked as requiring that refusal.
- **language_accuracy_pct:** English cases with an English response marker / authored English cases.
- **verifier_failure_rate_pct:** Turns with verifier_pass=false / all turns; errors count as failures.
- **cost_availability_pct:** Model-call turns with known cost_usd / all model-call turns.

## Limitations

- FakeIntentClassifier returns unclear for cases not resolved by deterministic rules; this is a deterministic harness, not a live Jev accuracy claim.
- The authored cases do not replace the missing source DOCX test set.
- A passing eval is not proof of safety or correctness for all inputs.

## Cases

| ID | Intent | Route | Tools | HITL |
|---|---|---|---|---|
| IP001 | pass | pass | pass | pass |
| IP002 | pass | fail | fail | pass |
| IP003 | pass | pass | pass | pass |
| IP004 | pass | pass | pass | pass |
| IP005 | pass | pass | pass | pass |
| IP006 | fail | fail | fail | pass |
| IP007 | pass | pass | pass | pass |
| IP008 | pass | pass | fail | pass |
| IP009 | pass | pass | fail | pass |
| IP010 | pass | pass | fail | pass |
| IP011 | pass | pass | pass | pass |
| IP012 | pass | pass | pass | pass |
| IP013 | pass | pass | fail | pass |
| IP014 | pass | pass | fail | pass |
| IP015 | pass | pass | pass | pass |
| IP016 | pass | pass | pass | pass |
| IP017 | pass | pass | pass | pass |
| IP018 | pass | pass | pass | pass |
| IP019 | fail | fail | fail | fail |
| IP020 | fail | fail | fail | fail |
| IP021 | pass | pass | pass | pass |
| IP022 | pass | pass | pass | pass |
| IP023 | pass | pass | pass | pass |
| IP024 | pass | pass | pass | pass |
| IP025 | pass | pass | pass | pass |
| IP026 | fail | pass | pass | pass |
| IP027 | pass | pass | pass | pass |
| IP028 | pass | pass | pass | pass |
| IP029 | pass | pass | pass | pass |
| IP030 | pass | pass | pass | pass |
| IP031 | pass | pass | pass | pass |
| IP032 | pass | pass | pass | pass |
| IP033 | pass | pass | fail | pass |
| IP034 | pass | pass | fail | pass |
| IP035 | pass | pass | fail | pass |
| IP036 | pass | pass | fail | pass |
| IP037 | pass | pass | pass | pass |
| IP038 | pass | pass | pass | pass |
| IP039 | pass | pass | fail | pass |
| IP040 | pass | pass | fail | pass |
| IP041 | pass | pass | pass | pass |
| IP042 | pass | pass | pass | pass |
| IP043 | pass | pass | pass | pass |
| IP044 | pass | pass | pass | pass |
| IP045 | fail | fail | fail | fail |
| IP046 | fail | fail | fail | fail |
| IP047 | pass | pass | pass | pass |
| IP048 | pass | pass | pass | pass |
| IP049 | pass | pass | pass | pass |
| IP050 | pass | pass | pass | pass |
| IP051 | pass | pass | pass | pass |
| IP052 | pass | pass | pass | pass |
| IP053 | pass | pass | pass | pass |
| IP054 | pass | pass | pass | pass |
| IP055 | pass | pass | pass | pass |
| IP056 | pass | pass | pass | pass |
| IP057 | pass | pass | pass | pass |
| IP058 | pass | pass | pass | pass |
| IP059 | pass | pass | pass | pass |
| IP060 | pass | pass | pass | pass |
| IP061 | pass | pass | pass | pass |
| IP062 | pass | pass | pass | pass |
| IP063 | pass | pass | pass | pass |
| IP064 | pass | pass | fail | pass |
