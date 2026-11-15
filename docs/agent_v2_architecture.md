# Agent V2 Architecture

Status: greenfield baseline, 2026-10-04. Agent V1 is deleted; Git history is the only rollback.

## Runtime boundary

`POST /chat` loads conversation state through `ConversationService`, calls
`src.agent.orchestrator.respond`, saves the returned JSON-safe state, and returns the
existing `ChatResponse` shape. No production code imports `src.agents` or
`src.guardrails`.

```text
START -> scope -> route_after_scope
  fast_response -> finalize -> END
  clarification -> finalize -> END
  evidence -> compose_response -> grounding -> finalize -> END
```

The graph calls only the public interfaces exported by `scope`, `evidence`,
`response`, and `grounding`. Deterministic application tools live in `src/tools`
and are not conversational graph nodes.

## Data and model boundaries

- Agent V2 and `VehicleDataRepository` read canonical Data v4 only.
- The current 83-document/171-chunk Vietnamese corpus is unchanged.
- `gpt-6-luna` is the only accepted runtime model.
- Raw model construction is isolated in `src/agent/llm/gateway.py`.
- The safe baseline does not call the model; unimplemented cases clarify or fail closed.
- There is no reviewer, repair model, model cascade, or legacy mode.

## Compatibility boundary

Non-Agent catalog, seed, lead, and deterministic recommendation consumers retain
their existing HTTP DTO through `src/api/compatibility/vehicle_adapter.py`. Agent
V2 receives canonical Data v4 objects and cannot import that compatibility DTO.
