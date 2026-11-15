# Agent V2 Ownership

Read `agent_v2_contract.md` and `AI_CODING_PREAMBLE.md` before editing.

## A — Scope

Owns `src/agent/scope/**` and `tests/agent_v2/scope/**`.
Public API: `classify_scope`. A may read `ConversationContext` and canonical
catalog identity helpers, but must not import B/C internals.

## B — Evidence

Owns `src/agent/evidence/**`, `src/rag/**`, `tests/agent_v2/evidence/**`, and
`tests/agent_v2/rag/**`. Public APIs: `collect_evidence`, `build_citations`.
B must preserve source, vehicle, configuration, applicability, unknown, and
conflict semantics. B does not import C.

## C — Response

Owns `src/agent/response/**`, `tests/agent_v2/response/**`, and later the listed
chat-specific frontend files. Public APIs: `match_faq`, `compose_response`,
`build_suggestions`. C receives all facts through `EvidenceBundle`; C must not
import DataRepository, RAG, or B internals.

## D — Integration

Owns `src/agent/orchestrator.py`, `graph.py`, `state.py`, `grounding/**`,
`llm/**`, `tests/agent_v2/integration/**`, and `tests/adversarial/**`. D calls
only A/B/C public APIs and does not rewrite their internals after work begins.

## Shared read-only

- `src/agent/contracts.py`
- `src/tools/**`
- `data_v4/structured/**`, `policies/**`, `sources/**`
- `tests/fixtures/agent_v2/**`

There is no ownership overlap. Shared changes require coordination and one editor.
