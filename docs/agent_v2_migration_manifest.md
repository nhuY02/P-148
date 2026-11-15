# Agent V2 Greenfield Migration Manifest

Date: 2026-10-04. The external sprint plan was supplied as
`AI_AGENT_CORE_TEAM_SPRINT_PLAN_V2_GREENFIELD_VI.md` and treated as the
authoritative V2 plan.

## Deleted

- Entire tracked `src/agents/**` runtime: graph, state, dialogue, router,
  semantic integrity, prompt loader/YAML prompts, all conversational nodes,
  old LLM chat/reviewer/repair chain, example tools, and package files.
- Entire tracked `src/guardrails/**`: attribution, input/output/numeric/scope,
  prompt-injection and tool-input V1 packages.
- `src/services/llm.py`; model construction now belongs to Agent V2 gateway.
- V1 behavior tests: `test_agent_flow.py`, `test_dialogue_runtime.py`,
  `test_graph.py`, `test_recommendation.py`, `test_semantic_integrity.py`, and
  the old chat-runtime test implementation.
- Obsolete Agent Core v1 contract/ownership/routing/mapping docs and P0 report.

## Moved or extracted

| Old path | New path |
|---|---|
| `src/agents/tools/cost_calculator.py` | `src/tools/cost_calculator.py` |
| `src/agents/tools/installment_calculator.py` | `src/tools/installment_calculator.py` |
| `src/agents/tools/store_locator.py` | `src/tools/store_locator.py` |
| `src/agents/tools/recommendation.py` | `src/tools/recommendation.py` |
| `src/agents/tools/catalog.py` | `src/tools/catalog.py` |
| `src/agents/tools/vehicle_compare.py` | `src/tools/vehicle_compare.py` |
| empty V1 `src/agents/tools/handoff.py` placeholder | new typed-independent `src/tools/handoff.py` |
| deterministic tool tests under `tests/test_agents/` | `tests/test_tools/` and `tests/test_rag.py` |

No conversational node was moved.

## Kept

- FastAPI routes, auth, SQLAlchemy models/session, DB persistence and
  `ConversationService`.
- Lead/staff/catalog/calculator APIs and frontend compatibility shape.
- `src/rag/**`, rewired to fixed Data v4 paths.
- Data v4 structured/policy/source/conflict data, 83 Vietnamese RAG documents,
  171 chunks, and existing validators/build/smoke scripts.
- Operational datasets under `data/` that are not the V3 vehicle/RAG knowledge base.

## Import rewrites

- `/chat`: `src.agent.orchestrator.respond`.
- Calculator HTTP endpoint: `src.tools.cost_calculator`,
  `installment_calculator`, and `store_locator`.
- Recommendation HTTP endpoint: `src.services.recommendation_service` →
  `src.tools.recommendation`.
- Catalog/DB/RAG non-Agent consumers receive the existing public DTO only via
  `src.api.compatibility.vehicle_adapter`.
- Agent V2 reads canonical Data v4 objects directly from `VehicleDataRepository`.

## Test replacement

- Added `tests/agent_v2/**` for contracts, graph, orchestrator, structural
  boundaries, Data-v4-only runtime, and owner scaffold tests.
- Added contract-validated shared fixtures under `tests/fixtures/agent_v2/**`.
- Replaced V1 chat API mocks with Agent V2 HTTP compatibility tests.
- Preserved and relocated deterministic tool/RAG tests.

## Zero-reference proof

Production `src/**/*.py` grep results after migration:

```text
src.agents               0
src.guardrails            0
answer_with_model_legacy  0
AGENT_CORE_MODE           0
GroundingReview           0
RepairReview              0
repair_model              0
DATA_VERSION              0
data/structured           0
```

Agent V2 therefore has no V1 or V3 runtime branch.

## Is the old `data/` directory safe to delete?

No. V3 vehicle/RAG knowledge is no longer referenced by Agent V2, but the
top-level `data/` directory still contains operational inputs used by catalog,
store, campaign, external-lookup, DB seed, and cost calculator paths. Delete or
migrate those operational datasets separately before considering removal of the
whole directory.
