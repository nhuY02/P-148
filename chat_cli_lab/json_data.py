"""Local JSON inspection files. They are outputs, not runtime input or FAQ evidence."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from uuid import uuid4


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f'.{path.name}.{uuid4().hex}.tmp')
    try:
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class SessionJournal:
    def __init__(self, directory, state):
        self.session_id = uuid4().hex
        self.path = Path(directory) / f'session_{self.session_id}.json'
        self.payload = {'schema_version': 1, 'session_id': self.session_id,
                        'note': 'Local inspection only; contains user input. Never loaded as FAQ or session state.',
                        'latest_state': state, 'history': []}
        self.record('start', state)

    def record(self, event, state, message=None, result=None):
        state = json.loads(json.dumps(state))
        item = {'event': event, 'at_utc': datetime.now(timezone.utc).isoformat(),
                'state': state}
        if message is not None:
            item['message'] = message
        if result is not None:
            # Do not dump raw provider responses, API configuration, or keys.
            item['result'] = json.loads(json.dumps({k: result[k] for k in (
                'answer', 'route', 'citations', 'units', 'faq_save', 'session_changes',
                'clarification', 'context_resolution', 'evidence_bundles', 'evidence_review',
                'feedback_review', 'tool_requests', 'tool_results', 'input_changes', 'presentation', 'answered_question') if k in result}))
            item['result']['decision'] = json.loads(json.dumps({
                k: v for k, v in result.get('decision', {}).items() if k in
                ('source', 'query_frame', 'rejected_query_frame', 'execution', 'faq_decision', 'faq_validation', 'routing', 'planner_error', 'session_review', 'source_selection', 'selected_evidence', 'source_error', 'source_feedback', 'faq_equivalence', 'source_scope_validation')}))
            item['result']['writer'] = {k: v for k, v in result.get('writer', {}).items()
                                        if k in ('called', 'applied', 'acceptance', 'reason', 'fallback')}
        self.payload['latest_state'] = state
        self.payload['history'].append(item)
        write_json(self.path, self.payload)
