# AI Coding Preamble — Agent V2

1. Read `agent_v2_contract.md`, `agent_v2_ownership.md`, and your owner tests before editing.
2. Implement only files in your ownership boundary. Do not change `src/agent/contracts.py` without an approved versioned decision.
3. Do not create another graph, orchestrator, repository, RAG stack, or LLM gateway.
4. Agent V2 is Data-v4-only. Never read Data v3 from `src/agent/**`.
5. Do not modify canonical Data v4 facts, IDs, enums, policies, sources, provenance, or conflict decisions.
6. Do not browse the web for vehicle facts or invent a missing fact.
7. Preserve `unknown`; never convert it to false, zero, or `not_supported`.
8. Do not hardcode dynamic price, range, policy fee, or warranty facts in response code.
9. Response code receives factual truth only through `EvidenceBundle`.
10. Every factual block must bind valid evidence IDs; URLs come only from the source registry.
11. The only runtime model is `gpt-6-luna`, constructed through `src/agent/llm/gateway.py`.
12. Prefer zero model calls for deterministic cases; routine target is one and ambiguous multi-turn target is at most two.
13. Never add a reviewer/repair chain or legacy runtime switch.
14. Run owner tests, structural tests, Data v4 validation, backend tests, Ruff, and relevant frontend checks.
15. Do not push or merge automatically.
