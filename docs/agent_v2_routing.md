# Agent V2 Routing

| Scope/result | Graph route | Evidence | LLM budget | Release rule |
|---|---|---|---:|---|
| Exact FAQ scaffold | evidence or fast response | Live evidence for dynamic facts | 0 | Finalize only after evidence binding where factual |
| Unsupported entity | fast response | None | 0 | No vehicle facts or citations |
| Obvious out-of-domain | fast response | None | 0 | Bounded scope message |
| Need clarification | clarification | None | 0 | Ask one concise question |
| Answerable/partial | evidence → compose → grounding | Data v4 only | baseline 0; target routine 1 | Fail closed on guard failure |
| Ambiguous semantic | future A classification | Typed context | target ≤2 | Never guess an entity/fact |

The V2 baseline intentionally returns clarification or insufficient-evidence
responses for cases whose intelligence belongs to A/B/C. No request silently
falls back to V1.
