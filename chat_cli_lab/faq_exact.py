"""Exact wording/alias cache gate, with explicit conflict handling."""
import json
from faq_hit import validate_hit, validate_review_exact


def lookup(store,data,message,slots,key_for):
    rows=store.exact_candidates(message,data.fingerprint)
    checks=[]
    hits=[]
    for row in rows:
        decision={'selected_key':row['canonical_key'],'relevance':'related','confidence':1}
        if row['status'] != 'grounded':
            # Review-only rows may help candidate discovery, but exact wording
            # alone does not verify their answer or sources.
            review_match = validate_review_exact(row, message)
            checks.append({'key':row['canonical_key'],'valid':False,
                           'exact_match':review_match.valid,
                           'reason':('review_only_discovery_only' if review_match.valid
                                     else review_match.reason)})
            continue
        check=validate_hit(decision,[row],message,slots,store,data,key_for)
        checks.append({'key':row['canonical_key'],'valid':check.valid,'reason':check.reason})
        if check.valid:
            hits.append(check)
    if not hits:
        return None,checks
    def signature(hit):
        if hit.row['validation_version']==3:
            metadata=json.loads(hit.row['conditions_json'])
            return json.dumps({k:metadata.get(k) for k in ('selection','source_records','tool_snapshot')},sort_keys=True)
        return json.dumps(hit.items,sort_keys=True)
    if len({signature(hit) for hit in hits})>1:
        checks.append({'valid':False,'reason':'exact_conflicting_answers'})
        return None,checks
    return sorted(hits,key=lambda hit:hit.row['canonical_key'])[0],checks
