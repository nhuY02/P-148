"""Part 12 proposal transport; acceptance belongs to part 13."""
from copy import deepcopy
from contract import validate_evidence_bundle


def writer_request(frame, bundles, parts):
    if len(frame["question_units"]) != len(bundles):
        raise ValueError("writer unit/bundle count mismatch")
    for bundle in bundles:
        validate_evidence_bundle(bundle, trusted_facts={f["fact_id"]: f for f in bundle["facts"]})
    # No raw question, history, source documents, canonical drafts or raw spans.
    units = [{k: deepcopy(u[k]) for k in ("operation", "entity_ids", "field", "negated")}
             | {"conditions": [{k: deepcopy(c[k]) for k in ("field", "operator", "value", "unit")}
                               for c in u["conditions"]]}
             for u in frame["question_units"]]
    return {"query_frame": {"operation": frame["operation"], "question_units": units},
            "evidence_bundles": deepcopy(bundles), "answer_parts": deepcopy(parts)}


def parse_proposal(result):
    """Check shape/size only, never certify facts or canonical privacy."""
    if not isinstance(result, dict) or set(result) != {"canonical_question", "answer_parts"}:
        raise ValueError("invalid writer proposal keys")
    canonical = result["canonical_question"]
    if canonical is not None and (not isinstance(canonical, str) or not canonical.strip() or len(canonical) > 500):
        raise ValueError("invalid canonical question")
    parts = result["answer_parts"]
    if not isinstance(parts, list) or len(parts) > 100:
        raise ValueError("invalid answer parts")
    for part in parts:
        if (not isinstance(part, dict) or set(part) != {"id", "text"} or
                not isinstance(part["id"], str) or not part["id"] or len(part["id"]) > 100 or
                not isinstance(part["text"], str) or not part["text"].strip() or len(part["text"]) > 2000):
            raise ValueError("invalid writer part")
    return deepcopy(result)
