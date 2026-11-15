# Agent V2 Contract 2.0

The executable, frozen contract is `src/agent/contracts.py` with
`AGENT_CORE_CONTRACT_VERSION = "2.0"`.

It defines `ScopeKind`, `Answerability`, `QueryClass`, `RetrievalNeed`,
`EntityRef`, `ScopeDecision`, `EvidenceKind`, `EvidenceItem`, `EvidenceBundle`,
`ResponseMode`, `AnswerBlock`, `ResponseDraft`, `GroundingResult`,
`SourceCitation`, `SuggestedAction`, `AgentResponse`, and `ConversationContext`.
All mutable fields use `default_factory`.

Public interfaces:

```python
async classify_scope(message, context) -> ScopeDecision
async collect_evidence(scope, context) -> EvidenceBundle
build_citations(used_evidence_ids, bundle) -> list[SourceCitation]
match_faq(message, scope) -> FAQMatch | None
async compose_response(message, scope, evidence, context, faq_match=None) -> ResponseDraft
build_suggestions(scope, context) -> list[SuggestedAction]
async respond(request, conversation_state, history) -> tuple[ChatResponse, dict]
```

Frozen invariants:

1. Unsupported entities never enter supported-vehicle reasoning.
2. Hard facts require valid evidence IDs.
3. `unknown` is not false, zero, or `not_supported`.
4. Evidence stays bound to vehicle and configuration.
5. Policy evidence applies only to eligible entities/configurations.
6. URLs originate from Evidence/source registry only.
7. Absolute safety claims fail without explicit support.
8. Unresolved contradictions cannot produce a certain factual answer.
9. Response code cannot read DataRepository or RAG directly.
10. Contract changes require integrator approval and a versioned decision.
