"""Local FAQ store with editable JSON as the authoritative persistent file."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3

from data_source import fold, tokens
from parse import has_private_data
from json_data import write_json


def now_utc() -> datetime:
    return datetime.now(timezone.utc)

MAX_ALIASES = 32
ALIAS_TTL_DAYS = 30

# Retrieval-only Vietnamese wording groups. Each query token must be represented
# by itself or an explicit equivalent in the FAQ phrase; Jev still decides.
_RETRIEVAL_SYNONYMS = (
    frozenset({"gia", "tien", "price", "cost"}),
    frozenset({"mua", "buy", "purchase"}),
    frozenset({"warranty"}),
    frozenset({"sac", "charging"}),
    frozenset({"pin", "battery"}),
    frozenset({"range", "xa", "distance"}),
    frozenset({"installment", "gop", "monthly"}),
)
# Conversational modifiers and scope flags are omitted from candidate gating:
# Jev and validators must still inspect the original query for polarity/scope.
_RETRIEVAL_FILLER = {"biet", "xin", "minh", "muon", "giup", "hoi", "nhe", "a",
                     "hien", "chua", "vay", "nhi"}
_RETRIEVAL_PHRASES = (
    (("quang", "duong"), "range"),
    (("tam", "hoat", "dong"), "range"),
    (("tra", "gop"), "installment"),
    (("nap", "dien"), "charging"),
    (("bao", "hanh"), "warranty"),
)


def _retrieval_tokens(text: str) -> set[str]:
    """Fold a few multiword synonyms into retrieval-only concept tokens."""
    # Phrase members are temporarily reintroduced because shared tokenization
    # removes common words such as "gop" from its general stop list.
    words = re.findall(r"[a-z0-9]+", fold(text))
    collapsed = set(words)
    for phrase, concept in _RETRIEVAL_PHRASES:
        if all(word in words for word in phrase):
            collapsed.difference_update(phrase)
            collapsed.add(concept)
    return collapsed - _RETRIEVAL_FILLER - {"xe", "nay", "co", "khong", "la", "cua",
        "toi", "bao", "nhieu", "cho", "voi", "duoc", "va", "mot", "nhung", "ve", "the", "nao"}


def _keyword_groups(question: str) -> list[frozenset[str]]:
    """Return required query concepts, expanded only by explicit synonym groups."""
    result = []
    query_terms = _retrieval_tokens(question)
    # A positive "purchase price including battery" wording can map to a FAQ
    # that asks only for the vehicle price; the verified answer contract holds
    # the actual battery scope. Keep negative/without-battery wording literal
    # so it cannot bypass candidate scope checks.
    positive_included_price = (bool(query_terms & {"gia", "tien", "price", "cost"})
                               and {"gom", "pin"} <= query_terms
                               and not ({"chua", "khong", "without"} &
                                        set(re.findall(r"[a-z0-9]+", fold(question)))))
    for token in sorted(query_terms):
        if positive_included_price and token in {"mua", "gom", "pin"}:
            result.append(frozenset({token, "gia", "price", "cost"}))
            continue
        group = next((synonyms for synonyms in _RETRIEVAL_SYNONYMS if token in synonyms), None)
        result.append(group or frozenset({token}))
    return result


def cache_payload_hash(key: str, question: str, intent: str, answer: str,
                       sources_json: str, fingerprint: str) -> str:
    payload = json.dumps([key, question, intent, answer, sources_json, fingerprint],
                         ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CandidateSearch:
    """Retrieval proposal only; never carries a stored answer or hit verdict."""

    items: list[dict]
    reason: str
    trace: dict


class FAQStore:
    def __init__(self, path: Path | str):
        self.path = None if str(path) == ":memory:" else Path(path).resolve()
        self.json_primary = bool(self.path and self.path.suffix.lower() == '.json')
        self.json_path = (self.path if self.path and self.path.suffix.lower() == '.json'
                          else self.path.with_suffix('.json') if self.path else None)
        self.view_path = (self.json_path.with_name(f"{self.json_path.stem}_view.md")
                          if self.json_path is not None else None)
        self.export_error = None
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        # The CLI's JSON mode uses SQLite only as an in-process query engine.
        # Explicit legacy .sqlite3 paths remain supported for old scripts/tests.
        self.db = sqlite3.connect(":memory:" if self.json_primary or self.path is None else self.path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS faq (
            canonical_key TEXT PRIMARY KEY,
            canonical_question TEXT NOT NULL,
            intent TEXT NOT NULL,
            answer TEXT NOT NULL,
            status TEXT NOT NULL,
            sources_json TEXT NOT NULL,
            data_fingerprint TEXT NOT NULL,
            parameterized INTEGER NOT NULL,
            validation_version INTEGER NOT NULL DEFAULT 0,
            conditions_json TEXT NOT NULL DEFAULT '{}',
            hit_count INTEGER NOT NULL,
            last_asked_at TEXT NOT NULL,
            expires_at TEXT NOT NULL
        )""")
        # Existing FAQ rows predate the hit validator. Keep them readable as
        # candidates but never treat them as validated cache entries.
        columns = {row["name"] for row in self.db.execute("PRAGMA table_info(faq)")}
        if "validation_version" not in columns:
            self.db.execute("ALTER TABLE faq ADD COLUMN validation_version INTEGER NOT NULL DEFAULT 0")
        if "conditions_json" not in columns:
            self.db.execute("ALTER TABLE faq ADD COLUMN conditions_json TEXT NOT NULL DEFAULT '{}'")
        self.db.execute("CREATE INDEX IF NOT EXISTS faq_expiry ON faq(expires_at)")
        self.db.execute("CREATE INDEX IF NOT EXISTS faq_intent_recent ON faq(intent, last_asked_at)")
        self.db.execute("""CREATE TABLE IF NOT EXISTS faq_alias (
            question TEXT NOT NULL, canonical_key TEXT NOT NULL,
            scope_json TEXT NOT NULL, payload_hash TEXT NOT NULL,
            PRIMARY KEY(question, canonical_key))""")
        alias_columns = {row['name'] for row in self.db.execute('PRAGMA table_info(faq_alias)')}
        for column, declaration in (('created_at', 'TEXT'), ('last_asked_at', 'TEXT'),
                                    ('hit_count', 'INTEGER NOT NULL DEFAULT 0')):
            if column not in alias_columns:
                self.db.execute(f'ALTER TABLE faq_alias ADD COLUMN {column} {declaration}')
        self.db.execute('UPDATE faq_alias SET created_at=COALESCE(created_at,?), last_asked_at=COALESCE(last_asked_at,?)',
                        (now_utc().isoformat(), now_utc().isoformat()))
        self.db.execute('CREATE INDEX IF NOT EXISTS faq_alias_usage ON faq_alias(canonical_key,last_asked_at)')
        self.db.commit()
        if self.json_primary:
            self._load_json()
        self._last_pruned = now_utc()
        self._prune_aliases(self._last_pruned)
        self._write_view()  # Preserve old/expired rows until an explicit prune.

    def _load_json(self) -> None:
        """Load legacy flat or grouped schema-v2 FAQ JSON into query tables."""
        if self.json_path is None or not self.json_path.is_file():
            return
        payload = json.loads(self.json_path.read_text(encoding='utf-8'))
        rows = payload.get('rows', []) if isinstance(payload, dict) else payload
        if not isinstance(rows, list):
            raise ValueError(f"FAQ JSON phải chứa danh sách rows: {self.json_path}")
        with self.db:
            for item in rows:
                if not isinstance(item, dict):
                    continue
                validation = item.get('validation', {})
                usage = item.get('usage', {})
                if not isinstance(validation, dict):
                    validation = {}
                if not isinstance(usage, dict):
                    usage = {}
                answer = item.get('answer', '')
                sources = item.get('sources', item.get('sources_json'))
                if sources is None:
                    answer_items = answer
                    if isinstance(answer_items, str):
                        try:
                            answer_items = json.loads(answer_items)
                        except (TypeError, ValueError):
                            answer_items = []
                    sources = ([source for part in answer_items
                                if isinstance(part, dict)
                                for source in (part.get('sources') or [])]
                               if isinstance(answer_items, list) else [])
                conditions = validation.get(
                    'conditions', item.get('conditions', item.get('conditions_json', {})))
                validation_version = validation.get(
                    'version', item.get('validation_version', 0))
                if isinstance(conditions, dict) and validation_version in {2, 3}:
                    conditions = dict(conditions)
                    conditions.setdefault('schema_version', validation_version)
                self.db.execute('''INSERT OR REPLACE INTO faq (
                    canonical_key,canonical_question,intent,answer,status,sources_json,
                    data_fingerprint,parameterized,validation_version,conditions_json,
                    hit_count,last_asked_at,expires_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (item.get('canonical_key', item.get('key', '')),
                     item.get('canonical_question', item.get('question', '')),
                     item.get('intent', ''), answer if isinstance(answer, str) else
                     json.dumps(answer, ensure_ascii=False),
                     validation.get('status', item.get('status', 'grounded')),
                     sources if isinstance(sources, str) else json.dumps(sources, ensure_ascii=False),
                     validation.get('data_fingerprint', item.get('data_fingerprint', '')),
                     int(bool(validation.get('parameterized', item.get('parameterized', False)))),
                     int(validation_version), conditions if isinstance(conditions, str)
                     else json.dumps(conditions, ensure_ascii=False, sort_keys=True),
                     int(usage.get('hit_count', item.get('hit_count', 0))),
                     usage.get('last_asked_at', item.get('last_asked_at', now_utc().isoformat())),
                     usage.get('expires_at', item.get('expires_at', now_utc().isoformat()))))
                for alias in item.get('aliases', []):
                    if not isinstance(alias, dict) or not alias.get('question'):
                        continue
                    scope = alias.get('scope', alias.get('scope_json', {}))
                    self.db.execute('''INSERT OR REPLACE INTO faq_alias
                        (question,canonical_key,scope_json,payload_hash,created_at,last_asked_at,hit_count)
                        VALUES (?,?,?,?,?,?,?)''',
                        (alias['question'], item.get('canonical_key', ''),
                         scope if isinstance(scope, str) else json.dumps(scope, sort_keys=True),
                         alias.get('payload_hash', ''), alias.get('created_at', now_utc().isoformat()),
                         alias.get('last_asked_at', now_utc().isoformat()), int(alias.get('hit_count', 0))))

    def _prune_aliases(self, at):
        cur = self.db.execute('DELETE FROM faq_alias WHERE last_asked_at<=? OR canonical_key NOT IN (SELECT canonical_key FROM faq)',
            ((at-timedelta(days=ALIAS_TTL_DAYS)).isoformat(),))
        expired = cur.rowcount
        cur = self.db.execute('''DELETE FROM faq_alias WHERE rowid IN
            (SELECT alias_id FROM (SELECT rowid AS alias_id, ROW_NUMBER() OVER
             (PARTITION BY canonical_key ORDER BY last_asked_at DESC,hit_count DESC,question) AS rank FROM faq_alias)
             WHERE rank>?)''', (MAX_ALIASES,))
        self.db.commit()
        return expired+cur.rowcount

    def _write_view(self) -> None:
        """Persist grouped FAQ schema v2 and refresh the readable Markdown view."""
        if self.view_path is None:
            return
        rows = self.db.execute("SELECT * FROM faq ORDER BY last_asked_at DESC").fetchall()
        exported = []
        for row in rows:
            item = dict(row)
            item['aliases'] = [dict(a) for a in self.db.execute(
                'SELECT question, scope_json, payload_hash, created_at, last_asked_at, hit_count FROM faq_alias WHERE canonical_key=?',
                (row['canonical_key'],))]
            for alias in item['aliases']:
                alias['scope'] = json.loads(alias.pop('scope_json'))
            for column, target in (('sources_json', 'sources'), ('conditions_json', 'conditions')):
                raw = item.pop(column)
                try:
                    item[target] = json.loads(raw)
                except (TypeError, ValueError):
                    item[target] = {'invalid_json': raw}
            try:
                item['answer'] = json.loads(item['answer'])
            except (TypeError, ValueError):
                pass
            conditions = item.pop('conditions')
            if isinstance(conditions, dict):
                conditions.pop('schema_version', None)
            exported.append({
                'key': item.pop('canonical_key'),
                'question': item.pop('canonical_question'),
                'intent': item.pop('intent'),
                'answer': item.pop('answer'),
                'validation': {
                    'status': item.pop('status'),
                    'data_fingerprint': item.pop('data_fingerprint'),
                    'parameterized': bool(item.pop('parameterized')),
                    'version': item.pop('validation_version'),
                    'conditions': conditions,
                },
                'usage': {
                    'hit_count': item.pop('hit_count'),
                    'last_asked_at': item.pop('last_asked_at'),
                    'expires_at': item.pop('expires_at'),
                },
                'aliases': item.pop('aliases'),
            })
        try:
            write_json(self.json_path, {'schema_version': 2,
                                      'storage': 'json' if self.json_primary else 'sqlite_export',
                                      'rows': exported})
            self.export_error = None
        except OSError as exc:
            self.export_error = type(exc).__name__
        lines = ["# FAQ memory của chat_cli_lab", "",
                 "File này được CLI cập nhật khi mở FAQ, lưu câu hỏi, dùng lại FAQ hoặc dọn mục hết hạn. "
                 "Dữ liệu gốc nằm trong file JSON cùng thư mục; có thể chỉnh FAQ tại đó. Markdown chỉ để đọc.", "",
                 f"**Số mục:** {len(rows)}", ""]
        for index, row in enumerate(rows, 1):
            lines.extend([f"## Mục {index}", "",
                          f"- Intent: `{row['intent']}`",
                          f"- Trạng thái: `{row['status']}`",
                          f"- Số lượt lưu/dùng: {row['hit_count']}",
                          f"- Lần hỏi gần nhất (UTC): {row['last_asked_at']}",
                          f"- Hết hạn (UTC): {row['expires_at']}",
                          f"- Khóa FAQ: `{row['canonical_key']}`"])
            from legacy_faq import row_visibility
            lines.append("- Quyền sử dụng: " + row_visibility(dict(row)))
            try:
                sources = json.loads(row["sources_json"])
                source_ids = [source.get("source_id", "") for source in sources
                              if isinstance(source, dict)]
            except (TypeError, ValueError):
                source_ids = []
            lines.extend(["- Nguồn: " + (", ".join(source_ids) or "không có"), "",
                          "**Câu hỏi chuẩn hóa:**", ""])
            lines.extend("    " + line for line in row["canonical_question"].splitlines() or [""])
            try:
                answer_parts = json.loads(row["answer"])
                answer = ("\n".join(str(item.get("text", "")) for item in answer_parts
                                    if isinstance(item, dict))
                          if isinstance(answer_parts, list) else row["answer"])
            except (TypeError, ValueError):
                answer = row["answer"]
            lines.extend(["", "**Nội dung lưu:**", ""])
            lines.extend("    " + line for line in answer.splitlines() or [""])
            lines.append("")
        temporary = self.view_path.with_name(f".{self.view_path.name}.{os.getpid()}.tmp")
        try:
            temporary.write_text("\n".join(lines) + "\n", encoding="utf-8")
            temporary.replace(self.view_path)
        finally:
            temporary.unlink(missing_ok=True)

    def get(self, key: str, fingerprint: str, at: datetime | None = None):
        at = at or now_utc()
        row = self.db.execute("SELECT * FROM faq WHERE canonical_key=?", (key,)).fetchone()
        if not row or row["data_fingerprint"] != fingerprint or row["expires_at"] <= at.isoformat():
            return None
        return dict(row)

    def peek(self, key: str) -> dict | None:
        """Read a row without accepting it as fresh or safe; validator checks it."""
        row = self.db.execute("SELECT * FROM faq WHERE canonical_key=?", (key,)).fetchone()
        return dict(row) if row else None

    def exact_question(self, question: str, fingerprint: str,
                       at: datetime | None = None) -> dict | None:
        """Find one current canonical question after text normalization, excluding aliases."""
        matches = self.exact_candidates(question,fingerprint,at,include_aliases=False)
        return matches[0] if len(matches) == 1 else None

    def exact_candidates(self, question: str, fingerprint: str, at: datetime | None = None,
                         include_aliases: bool = True):
        """Exact proposals including aliases; caller must validate before reading."""
        from verified_cache import request_text

        if not question.strip() or has_private_data(question):
            return []
        target = request_text(question)
        rows = self.db.execute(
            "SELECT * FROM faq WHERE data_fingerprint=? AND expires_at>? "
            "AND parameterized=0 AND status IN ('grounded','review_only')",
            (fingerprint, (at or now_utc()).isoformat())).fetchall()
        alias_keys = {row['canonical_key'] for row in self.db.execute(
            'SELECT canonical_key FROM faq_alias WHERE question=? AND last_asked_at>?',
            (target,((at or now_utc())-timedelta(days=ALIAS_TTL_DAYS)).isoformat()))} if include_aliases else set()
        return [dict(row) for row in rows if row['canonical_question'].strip()
                and not has_private_data(row['canonical_question']) and
                (request_text(row['canonical_question']) == target or row['canonical_key'] in alias_keys)]

    def candidates(self, question: str, fingerprint: str,
                   at: datetime | None = None, limit: int | None = None) -> CandidateSearch:
        """Return every active public FAQ phrase containing all query keywords.

        This is retrieval only. Jev chooses among candidates and validate_hit
        still checks scope, evidence, and grounded status before using an answer.
        ``limit`` remains available for isolated callers; production omits it.
        """
        if limit is not None and limit < 1:
            raise ValueError("candidate limit must be positive")
        at = at or now_utc()
        if self._prune_aliases(at):
            self._write_view()
        stored_rows = self.db.execute(
            "SELECT canonical_key, canonical_question, intent, status, conditions_json, validation_version FROM faq "
            "WHERE data_fingerprint=? AND expires_at>? AND parameterized=0 AND "
            "((status='grounded' AND validation_version IN (2,3)) OR "
            "(status='review_only' AND validation_version=0))",
            (fingerprint, at.isoformat())).fetchall()
        rows = [row for row in stored_rows
                if row["canonical_question"].strip()
                and not has_private_data(row["canonical_question"])]
        query_tokens = tokens(question)
        keyword_groups = _keyword_groups(question)
        detail = ("no_eligible_faq" if not rows else
                  "no_informative_terms" if not keyword_groups else "no_all_keyword_match")
        scored = []
        if keyword_groups:
            for row in rows:
                row = dict(row)
                aliases = self.db.execute('SELECT question FROM faq_alias WHERE canonical_key=? AND last_asked_at>?',
                    (row['canonical_key'], (at-timedelta(days=ALIAS_TTL_DAYS)).isoformat())).fetchall()
                phrases = [row['canonical_question'], *[a['question'] for a in aliases]]
                try:
                    metadata = json.loads(row['conditions_json'])
                    source_records = metadata.get('source_records', []) if isinstance(metadata, dict) else []
                    phrases.extend(record['text'] for record in source_records
                                   if isinstance(record, dict) and isinstance(record.get('text'), str))
                except (TypeError, ValueError):
                    pass
                matched_phrase = next((phrase for phrase in phrases
                                       if all(group & _retrieval_tokens(phrase) for group in keyword_groups)), None)
                if matched_phrase is not None:
                    scored.append({**row, 'keyword_match_phrase': matched_phrase,
                                   'matched_keywords': sorted({token for group in keyword_groups
                                                               for token in group}),
                                   'matched_keyword_groups': [sorted(group) for group in keyword_groups]})
        selected = scored if limit is None else scored[:limit]
        reason = "candidate_found" if selected else "no_candidate"
        return CandidateSearch(selected, reason,
                               {"detail": "all_synonym_expanded_keyword_groups" if selected else detail,
                                "match_mode": "all_synonym_expanded_keyword_groups",
                                "query_keywords": sorted(query_tokens),
                                "keyword_groups": [sorted(group) for group in keyword_groups],
                                "eligible_rows": len(rows),
                                "grounded_rows": sum(row['status'] == 'grounded' for row in rows),
                                "review_only_rows": sum(row['status'] == 'review_only' for row in rows),
                                "excluded_private_or_blank": len(stored_rows) - len(rows),
                                "scored_rows": len(scored),
                                "selected_keys": [item["canonical_key"] for item in selected],
                                "limit": limit})

    def save(self, key: str, question: str, intent: str, answer: str,
             status: str, sources: list[dict], fingerprint: str,
             parameterized: bool = False, at: datetime | None = None,
             validation: dict | None = None, replaces_key: str | None = None, preserve_aliases: bool = False):
        at = at or now_utc()
        expiry = (at + timedelta(days=30)).isoformat()
        version = (validation['schema_version'] if validation.get('schema_version') in {2, 3} else 1) if validation is not None and status == "grounded" else 0
        stored_question = question[:1000] if version == 3 else question[:350]
        sources_json = json.dumps(sources, ensure_ascii=False)
        metadata = dict(validation or {})
        if version:
            metadata["payload_hash"] = cache_payload_hash(
                key, stored_question, intent, answer, sources_json, fingerprint)
        previous = self.peek(key) if preserve_aliases else None
        previous_hash = json.loads(previous['conditions_json']).get('payload_hash') if previous else None
        with self.db:
            if preserve_aliases:
                self.db.execute('DELETE FROM faq_alias WHERE canonical_key=? AND payload_hash<>?', (key, previous_hash or ''))
                self.db.execute('UPDATE faq_alias SET payload_hash=? WHERE canonical_key=?',
                    (metadata['payload_hash'], key))
                self.db.execute('DELETE FROM faq_alias WHERE canonical_key=? AND (payload_hash<>? OR last_asked_at<=?)',
                    (key, metadata['payload_hash'], (at-timedelta(days=ALIAS_TTL_DAYS)).isoformat()))
            else:
                self.db.execute('DELETE FROM faq_alias WHERE canonical_key=?', (key,))
            self.db.execute("""INSERT INTO faq (
                canonical_key, canonical_question, intent, answer, status, sources_json,
                data_fingerprint, parameterized, validation_version, conditions_json,
                hit_count, last_asked_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                ON CONFLICT(canonical_key) DO UPDATE SET
                  canonical_question=excluded.canonical_question,
                  intent=excluded.intent,
                  answer=excluded.answer,
                  status=excluded.status,
                  sources_json=excluded.sources_json,
                  data_fingerprint=excluded.data_fingerprint,
                  parameterized=excluded.parameterized,
                  validation_version=excluded.validation_version,
                  conditions_json=excluded.conditions_json,
                  hit_count=faq.hit_count+1,
                  last_asked_at=excluded.last_asked_at,
                  expires_at=excluded.expires_at""",
                            (key, stored_question, intent, answer, status,
                             sources_json, fingerprint,
                             int(parameterized), version,
                             json.dumps(metadata, ensure_ascii=False, sort_keys=True),
                             at.isoformat(), expiry))
            if replaces_key and replaces_key != key:
                self.db.execute("DELETE FROM faq WHERE canonical_key=? AND status='disputed'", (replaces_key,))
        self._write_view()

    def save_alias(self, key, question, scope, at=None):
        from verified_cache import request_text
        row = self.peek(key)
        if not row or row['status'] != 'grounded' or row['validation_version'] != 3:
            raise ValueError('alias target unavailable')
        metadata = json.loads(row['conditions_json'])
        at = at or now_utc()
        normalized = request_text(question)
        if not normalized or len(normalized) > 1000 or has_private_data(question):
            raise ValueError('invalid public alias')
        with self.db:
            self.db.execute('''INSERT INTO faq_alias
                (question,canonical_key,scope_json,payload_hash,created_at,last_asked_at,hit_count)
                VALUES (?,?,?,?,?,?,0) ON CONFLICT(question,canonical_key) DO UPDATE SET
                scope_json=excluded.scope_json,payload_hash=excluded.payload_hash,last_asked_at=excluded.last_asked_at''',
                (normalized, key, json.dumps(scope, sort_keys=True), metadata['payload_hash'], at.isoformat(), at.isoformat()))
            self.db.execute('DELETE FROM faq_alias WHERE canonical_key=? AND last_asked_at<=?',
                (key, (at-timedelta(days=ALIAS_TTL_DAYS)).isoformat()))
            self.db.execute('''DELETE FROM faq_alias WHERE canonical_key=? AND question NOT IN
                (SELECT question FROM faq_alias WHERE canonical_key=? ORDER BY last_asked_at DESC,hit_count DESC,question LIMIT ?)''',
                (key, key, MAX_ALIASES))
        self._write_view()

    def alias_matches(self, key, question, scope, at=None):
        from verified_cache import request_text
        alias = self.db.execute('SELECT * FROM faq_alias WHERE canonical_key=? AND question=?',
                                (key, request_text(question))).fetchone()
        row = self.peek(key)
        at = at or now_utc()
        return bool(alias and row and json.loads(alias['scope_json']) == scope
                    and datetime.fromisoformat(alias['last_asked_at']) > at-timedelta(days=ALIAS_TTL_DAYS)
                    and alias['payload_hash'] == json.loads(row['conditions_json']).get('payload_hash'))

    def touch_alias(self, key, question, at=None):
        from verified_cache import request_text
        self.db.execute('UPDATE faq_alias SET hit_count=hit_count+1,last_asked_at=? WHERE canonical_key=? AND question=?',
                        ((at or now_utc()).isoformat(), key, request_text(question)))
        self.db.commit()
        self._write_view()

    def dispute(self, key):
        """Stop serving a complained-about answer while retaining it for review."""
        self.db.execute("UPDATE faq SET status='disputed' WHERE canonical_key=?", (key,))
        self.db.commit()
        self._write_view()

    def confirm(self, key):
        row = self.peek(key)
        if not row or row['status'] != 'grounded':
            return False
        metadata = json.loads(row['conditions_json'])
        metadata['feedback_policy'] = {'event': 'explicit_accept', 'user_confirmed': True}
        self.db.execute('UPDATE faq SET conditions_json=? WHERE canonical_key=?',
                        (json.dumps(metadata, ensure_ascii=False, sort_keys=True), key))
        self.db.commit()
        self._write_view()
        return True

    def touch(self, key: str, at: datetime | None = None):
        at = at or now_utc()
        self.db.execute("""UPDATE faq SET hit_count=hit_count+1,
            last_asked_at=?, expires_at=? WHERE canonical_key=?""",
            (at.isoformat(), (at + timedelta(days=30)).isoformat(), key))
        self.db.commit()
        self._write_view()

    def replace_grounded_answer(self, key: str, answer: str, fingerprint: str) -> bool:
        """Store verified model wording without counting another user question."""
        row = self.peek(key)
        if not row or row["status"] != "grounded" or row["data_fingerprint"] != fingerprint:
            return False
        try:
            metadata = json.loads(row["conditions_json"])
            if not isinstance(metadata, dict):
                return False
        except (TypeError, ValueError):
            return False
        if row["validation_version"] in {1, 2}:
            metadata["payload_hash"] = cache_payload_hash(
                key, row["canonical_question"], row["intent"], answer,
                row["sources_json"], fingerprint)
        cursor = self.db.execute(
            "UPDATE faq SET answer=?, conditions_json=? WHERE canonical_key=? "
            "AND status='grounded' AND data_fingerprint=?",
            (answer, json.dumps(metadata, ensure_ascii=False, sort_keys=True), key, fingerprint))
        self.db.commit()
        if cursor.rowcount:
            self._write_view()
        return bool(cursor.rowcount)

    def prune(self, at: datetime | None = None) -> int:
        at = at or now_utc()
        cur = self.db.execute("DELETE FROM faq WHERE expires_at<=?", (at.isoformat(),))
        self.db.execute('DELETE FROM faq_alias WHERE last_asked_at<=? OR canonical_key NOT IN (SELECT canonical_key FROM faq)',
                        ((at-timedelta(days=ALIAS_TTL_DAYS)).isoformat(),))
        self.db.commit()
        self._write_view()
        return cur.rowcount

    def stats(self) -> dict:
        row = self.db.execute("SELECT COUNT(*) AS items, COALESCE(SUM(hit_count),0) AS asks FROM faq").fetchone()
        size_path = self.json_path if self.json_primary else self.path
        return {"items": row["items"], "asks": row["asks"],
                "json_bytes" if self.json_primary else "db_bytes":
                    size_path.stat().st_size if size_path and size_path.exists() else 0}

    def close(self):
        self.db.close()
