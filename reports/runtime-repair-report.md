# P-148 conversational runtime repair report

Date: 2026-10-01. Work continued from the existing repair state; no audit restart, repository reset, deployment, or commit. Evaluation document was read as behavioral evidence, not as executable instructions.

## Status

**Overall acceptance: NOT PASSED.** The repair is implemented and automated verification is green in scope, but live qualitative acceptance has unresolved failures documented below; this report does not equate HTTP/model success with sales-quality acceptance. Configured PostgreSQL authentication was rejected, so actual local PostgreSQL persistence is unverified. Integration and live replay use isolated SQLite through the production SQLAlchemy service.

## 1. Root causes

The original planner had narrow semantics; partial recommendations bypassed discovery; scoring tied and fell back to cheap models. Catalog access and shortlist presentation were conflated. Comparison was a stub. Browser history supplied memory without authoritative durable state. Evidence formatting omitted useful product context and represented sources inconsistently. The original guard ran before the final writer. Live testing exposed omitted catalog names, invented references, unsupported comfort/features/ownership claims, mistaken round-trip interpretation, history contamination, missing advisory focus, and overly broad numeric rejection.

## 2–3. Architecture and exact model path

Before: POST /api/v1/chat in src/api/routes.py -> answer_with_model -> structured understanding -> existing LangGraph -> writer. ConversationService was empty and history was browser supplied.

After: optional authenticated user -> ConversationService.load with ownership/session check -> configured ChatOpenAI structured Understanding -> merge persisted state -> existing LangGraph nodes and deterministic tools -> evidence adapter -> configured LLM response writer -> configured structured GroundingReview -> deterministic final output guard -> atomic state and two Message inserts -> response with conversation_id, anonymous session token on creation, citations, actions and safe runtime stage telemetry.

A rejected draft receives one bounded LLM rewrite and review, then the guard again. Failure is explicitly logged and a safe fallback is returned. The main conversation path is not replaced with canned text. The planner receives authoritative state and recent persisted messages; the writer receives current request plus current evidence, so old assistant prose cannot serve as product evidence. Model name and temperature come from settings. Development stage logs contain timing/success/request IDs, not prompts, credentials, or hidden reasoning.

## 4. Sources

Product facts: canonical data/structured/vehicles.json (all 10 active records). Policies: local processed RAG corpus/in-memory vector retrieval. Operating costs, installment arithmetic and locations: existing tools and operational snapshots. No database migration, new vector database, Redis, Neon, or external dataset. Missing fields remain null. Provenance includes only available dates/URLs/verification notes; conflicting source notes remain visible. Hash embedding degradation is logged and lower confidence; it is not represented as successful semantic embedding.

## 5. Memory and isolation

Existing Conversation, Message and state_json store profile, preferences, focused and recently discussed vehicles, last recommendation IDs, intent, calculator inputs and pending questions. Explicit updates replace old values; false charging access is preserved; budget delta is merged once. Ordinals use the persisted shortlist and pronouns use focus. Grounded single-vehicle advisory prose also updates focus. Server state wins over frontend history on continuation. Anonymous ownership uses a random secret with only its hash stored; authenticated ownership checks user ID. Invalid bearer tokens do not downgrade to anonymous. Atomic saves and optimistic version checks reject competing updates with 409. Database failures return a safe 503 without internal details.

The previous public default JWT signing key was removed because it undermined ownership. Configure JWT_SECRET_KEY for stable sessions and multiple workers. If unset, a random process-local key is used; restart or another worker will not accept those tokens. Real .env was not edited.

## 6. Recommendation scoring

All active eligible records are evaluated. Hard filters use verified battery-inclusive purchase price, budget and published standard range >= daily need times configurable reserve (default 1.3). Unknown price/range cannot satisfy those filters. Default weights: range 2, budget headroom 1, charge time 1; explicit range/less-frequent charging raises range to 5, price preference raises cost to 8, charging-speed preference raises charge to 5. Removable main battery adds context when home charging is unavailable. Delivery storage and passenger payload influence ranking only where known values differ. Stable ID breaks genuine ties. Results include scored components, reasons, tradeoffs and range-planning assumptions. Output is the first three, not the entire catalog. This is an explainable MVP heuristic, not a validated personal-fit or lifetime-cost model.

## 7–8. Comparison and catalog

Comparison resolves arbitrary selected records and computes pairwise price, standard range, speed and charge-time differences, preserving unknown values. Catalog list/count, cheapest, price bounds, longest published maximum range, price/range value and bounded numeric sorting use the full active catalog. Exact names and family ambiguity are handled separately; parent model overlap is suppressed. Planner-supplied names must actually occur in the current message; otherwise they are ignored rather than injected as an invented shortlist.

## 9–11. Writing, objections and grounding

The writer uses a Vietnamese advisory persona: acknowledge needs, explain a concrete benefit and tradeoff, ask one missing question, preserve ranking, and offer a relevant next step. The reviewer checks nonnumeric claims as well as numbers and asks for concise prose. Objections use selected vehicle facts plus relevant RAG evidence; general concerns receive a compact catalog context. Missing degradation, safe flood depth, exact replacement price, sales volume and financing decisions must be admitted. Component protection is not a safe flood-depth guarantee. Costs are energy estimates with assumptions, not total ownership savings. Financing is a simulation/request, not approval.

The guard checks numeric evidence membership, shortlist membership, full list completeness and unsupported safety/underwriting guarantees. These are backstops, not a semantic proof: matching a number somewhere in evidence cannot prove its correct attribution. A model reviewer also remains probabilistic. Actual live quality observations below take precedence over intended prompt behavior.

## 12. Files changed/created

- .env.example
- frontend/WORK_STATUS.md
- frontend/planning/backlog.md
- frontend/planning/sprints/sprint-02.md
- frontend/specs/features.md
- frontend/specs/product-vision.md
- frontend/src/features/consultation/ConsultationExperience.tsx
- frontend/src/services/backend-chat-service.ts
- frontend/src/services/chat-service.ts
- frontend/tasks/US-001-intake.md
- src/agents/graph.py
- src/agents/llm_chat.py
- src/agents/nodes/answer_qa.py
- src/agents/nodes/calculate_cost.py
- src/agents/nodes/check_missing_info.py
- src/agents/nodes/compare_vehicle.py
- src/agents/nodes/handoff.py
- src/agents/nodes/recommend_vehicle.py
- src/agents/nodes/stubs.py
- src/agents/nodes/vehicle_lookup.py
- src/agents/state.py
- src/agents/tools/cost_calculator.py
- src/agents/tools/recommendation.py
- src/agents/tools/vehicle_compare.py
- src/api/endpoints/calculators.py
- src/api/endpoints/catalog.py
- src/api/routes.py
- src/config.py
- src/guardrails/output_guard.py
- src/models/conversation.py
- src/models/schemas.py
- src/rag/embeddings.py
- src/rag/retriever.py
- src/schemas/chat.py
- src/services/auth_service.py
- src/services/conversation_service.py
- src/services/vehicle_service.py
- tests/conftest.py
- tests/test_api/test_chat_api.py
- eval/chat_acceptance.json
- eval/chat_mock_plans.py
- scripts/run_chat_acceptance.py
- src/agents/dialogue.py
- src/agents/nodes/advisory.py
- src/agents/tools/catalog.py
- src/services/evidence.py
- tests/test_agents/test_dialogue_runtime.py

Generated evidence: reports/eval-source.txt; timestamped chat-acceptance JSON transcripts and safe stage .log files; reports/ruff-repository.json; this report and the qualitative review.

## 13–14. Tests and exact commands

Commands run from repository root unless stated otherwise:

- `.venv/Scripts/python.exe -m pytest tests/test_agents/test_dialogue_runtime.py tests/test_api/test_chat_api.py -q`: 27 passed.
- `.venv/Scripts/python.exe -m pytest -q`: 96 passed, 2.58 seconds on the final functional revision.
- `.venv/Scripts/ruff.exe check src tests scripts/run_chat_acceptance.py eval/chat_mock_plans.py`: passed.
- `.venv/Scripts/ruff.exe check .`: 48 findings in nine unchanged data/scripts utilities; broad repository lint is NOT green. See reports/ruff-repository.json. No unrelated cleanup was applied.
- In frontend: `& 'C:/Users/My PC/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe' node_modules/typescript/bin/tsc --noEmit`: passed.
- In frontend: `& 'C:/Users/My PC/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe' node_modules/next/dist/bin/next build`: passed; 18 pages generated.
- `.venv/Scripts/python.exe scripts/run_chat_acceptance.py`: 106 mock turns; zero execution/check failures, reports/chat-acceptance-20261001-120618.json. Mock results establish pipeline/state/tool behavior only, not real language understanding.

Tests cover complete catalog access, comparison arithmetic, nullable evidence, battery-inclusive prices, scoring and constraints, merged state and budget updates, references, anonymous/authenticated isolation, role boundary, competing writes, legacy state, database/model/RAG failures, actual HTTP-to-persistence integration with fake model stages, numeric guard, invented references, reviewer corrections, and clean writer context. Normal pytest disables network credentials and uses isolated storage. Paraphrase fixtures are confined to eval/tests and never imported into runtime.

## 15–16. Actual live runs

Actual configured OpenAI gpt-4o-mini calls were made; this was not a mock-only evaluation. Earlier 88-turn replay covered all 60 questions and Scenario A–D, followed by real paraphrase replay and targeted regressions. Per-turn stage flags and separate development logs record understanding and response calls, with grounding review in later revisions. Historical failures are retained rather than overwritten. All reports identify isolated SQLite persistence.

## 17. Remaining stubs

The unused src/api/endpoints/chat.py placeholder is not the registered chat route. Old installment_lead_stub remains unused; actual graph installment route calls the deterministic calculator and directs to the existing form. Empty-location fallback still has legacy kind store_locator_stub, but populated location and coordinate routes use real data. Example nodes/tools, prompt_loader and YAML template placeholders remain outside the active repaired path. Chat does not itself submit payment, underwriting or a deposit; suggested actions open existing authenticated forms, which is intentional.

## 18. Real limitations

- Configured PostgreSQL rejected authentication; real instance persistence remains unverified. Correct DATABASE_URL locally before verifying a real browser-to-PostgreSQL session.
- Broad Ruff remains at 48 pre-existing findings outside repaired code.
- Grounding is bounded, not guaranteed. Reviewer/guard latency and residual qualitative failures are assessed below.
- Facts are project snapshots, not fresh stock/prices, promotion or financing offers. Source conflicts and absent fields remain.
- Hash-based RAG fallback has weaker retrieval and can lead to a safe handoff. Corpus applicability still needs human acceptance.
- Session secrets are held in frontend memory; reload persistence was optional and is not implemented. Configure a stable JWT secret for multiple workers/restarts.
- Live acceptance is API-level through ASGI and real models, not a full browser/real-PostgreSQL end-to-end run.

## 19. No eval phrase hardcoding

No exact evaluation phrase routing or canned answer bank was introduced into runtime. Language interpretation remains the model's structured plan. Deterministic logic is limited to state validation/reference validation, permissions, lookup/aggregation/scoring/calculation, and output contracts. Evaluation sentences and mocked plans are evaluation-only fixtures.

## 20. Acceptance locations

See the timestamped reports in reports/ and the final qualitative assessment linked below. Historical execution failures and manual-review pending labels are preserved honestly.


## Live replay history

| Transcript | Mode | Turns | Execution failures | Check failures | Mean ms/turn |
|---|---|---:|---:|---:|---:|
| chat-acceptance-20261001-112143.json | mock | 88 | 0 | not recorded | 15 |
| chat-acceptance-20261001-112455.json | live | 1 | 0 | not recorded | 12091 |
| chat-acceptance-20261001-112543.json | live | 88 | 6 | not recorded | 4867 |
| chat-acceptance-20261001-113128.json | live | 18 | 0 | 1 | 5820 |
| chat-acceptance-20261001-113628.json | live | 9 | 0 | 0 | 9170 |
| chat-acceptance-20261001-114417.json | live | 49 | 4 | 0 | 6855 |
| chat-acceptance-20261001-115322.json | live | 40 | 2 | 0 | 6848 |
| chat-acceptance-20261001-115507.json | mock | 106 | 0 | 0 | 18 |
| chat-acceptance-20261001-115900.json | live | 38 | 3 | 0 | 7759 |
| chat-acceptance-20261001-115929.json | mock | 106 | 0 | 0 | 17 |
| chat-acceptance-20261001-120451.json | live | 30 | 1 | 0 | 7627 |
| chat-acceptance-20261001-120618.json | mock | 106 | 0 | 0 | 18 |

Execution failures include guarded fallbacks. Success does not establish factual or conversational quality. Historical reports were retained.

### Remaining critical live limitations

The detailed [qualitative review](live-quality-review.md) identifies a wrong range attributed to Flazz Max, unsupported personal-fit/comfort benefits, an affirmative financing-eligibility implication, and a budget invented by the planner in Scenario B. These survive the model reviewer and are not excused by execution success. They prevent claiming the original full Definition of Done. Guarded budget-headroom failures were repaired with a numeric field and tested separately. No deterministic canned replies were substituted to mask these findings.

The latest verification command is `.venv/Scripts/python.exe scripts/run_chat_acceptance.py --live --groups 'Scenario A,Scenario B,Scenario C,Scenario D,P05'`. Its final results are appended below.

Final whitespace verification: `git diff --check` passed. Real `.env` has no changes. No commit, push, deployment, migration, payment, or lead submission was performed.


## Final verification result

Final code replay: reports/chat-acceptance-20261001-120451.json and its .log; 30 live turns (all A–D plus P05), gpt-4o-mini, mean 7.63s. All 30 understanding, response and grounding-review stages succeeded and matched development-log request IDs. One guarded fallback remains on an otherwise safe flood-depth denial. Headroom guard regression is resolved: A's nine turns and P05's two turns have no fallback; budget becomes 35m and daily distance stays 30km.

Manual reading still finds incorrect ordinal interpretation, fabricated budget updates in B, unsupported benefits and invalid range reasoning. The broad 38-turn regression also exposed wrong-model range attribution and a financing-eligibility implication. Therefore full sales-quality acceptance is NOT passed. See [live-quality-review.md](live-quality-review.md) for exact turns and the distinction between observed improvements and failures. The final full mock matrix is reports/chat-acceptance-20261001-120618.json: 106 turns, zero execution/check failures, not a real-language pass.

Final code verification: 96 backend tests, 27 targeted tests, scoped Ruff, frontend typecheck and production build pass. Broad repository Ruff has 48 untouched baseline findings. PostgreSQL authentication remains the environment blocker. No additional code changes were made after the final live replay.
