"""Read-only exact FAQ content authored from Data v4 for the web/CLI runtime."""

from __future__ import annotations

import json
import hashlib
from pathlib import Path
import re
from urllib.parse import urlsplit

from data_source import fold


# Conservative Vietnamese phrase normalization. Keep answer-changing terms
# such as negation, battery inclusion, model names, quantities and capabilities
# distinct; this table only contains wording variants with the same meaning.
_SYNONYM_GROUPS = (
    ("sac pin", "nap pin", "nap dien", "sac dien"),
    ("tai nha", "o nha"),
    ("the nao", "nhu the nao", "nhu nao", "lam the nao", "lam sao", "ra sao"),
    ("bao duong", "bao tri"),
    ("bo sac", "cuc sac", "cu sac"),
    ("khoang kin", "khoang bi", "khong gian kin"),
    ("luu tru", "bao quan", "cat giu"),
    ("ngap nuoc", "bi ngap nuoc"),
    ("xe may dien", "xe dien"),
    ("mau xe", "dong xe"),
    ("loi dien", "su co dien", "truc trac dien"),
    ("khi nao", "luc nao"),
    ("the nao cho an toan", "sao cho an toan"),
    ("the nao cho an toan", "lam sao cho an toan", "ra sao cho an toan"),
    ("the nao cho an toan", "the nao an toan"),
)

_PHRASE_ALIASES = sorted(
    ((variant, group[0]) for group in _SYNONYM_GROUPS for variant in group[1:]),
    key=lambda pair: len(pair[0]),
    reverse=True,
)

# These words can change intent/scope, so typo recovery must never alter them.
_SENSITIVE_TOKENS = {
    "khong", "chua", "khac", "luon", "nen", "can", "co", "duoc",
    "dung", "ngung", "tiep", "tuc", "ngoai", "truoc", "sau", "moi",
    "mot", "hai", "ba", "bon", "nam", "sau", "bay", "tam", "chin",
    "muoi", "nhat", "nhieu", "toan", "bao", "khong", "giong", "doi",
    "thay", "tuy", "theo", "den", "toi", "hon", "kem", "ngay",
}


def _key(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", fold(text)))


def _synonym_key(key: str) -> str:
    normalized = f" {key} "
    for source, target in _PHRASE_ALIASES:
        normalized = re.sub(rf"(?<![a-z0-9]){re.escape(source)}(?![a-z0-9])",
                            f" {target} ", normalized)
    return " ".join(normalized.split())


def _one_typo(left: str, right: str) -> bool:
    """Accept one conservative edit in a content word, including transposition."""
    if left == right or left in _SENSITIVE_TOKENS or right in _SENSITIVE_TOKENS:
        return False
    if left.isdigit() or right.isdigit():
        return False
    if len(left) < 4 or len(right) < 4:
        # Short Vietnamese words carry a lot of grammar and polarity. Permit
        # only an adjacent transposition (e.g. "tịa" -> folded "tia" -> "tai").
        if len(left) != len(right) or len(left) < 3:
            return False
        mismatches = [i for i, (a, b) in enumerate(zip(left, right)) if a != b]
        return (len(mismatches) == 2 and mismatches[1] == mismatches[0] + 1
                and left[mismatches[0]] == right[mismatches[1]]
                and left[mismatches[1]] == right[mismatches[0]])

    if abs(len(left) - len(right)) > 1:
        return False
    if len(left) == len(right):
        mismatches = [i for i, (a, b) in enumerate(zip(left, right)) if a != b]
        if len(mismatches) == 1:
            return True
        return (len(mismatches) == 2 and mismatches[1] == mismatches[0] + 1
                and left[mismatches[0]] == right[mismatches[1]]
                and left[mismatches[1]] == right[mismatches[0]])

    shorter, longer = sorted((left, right), key=len)
    i = j = edits = 0
    while i < len(shorter) and j < len(longer):
        if shorter[i] == longer[j]:
            i += 1
            j += 1
        else:
            edits += 1
            j += 1
            if edits > 1:
                return False
    return True


class CuratedFAQ:
    """FAQ content with conservative exact, synonym, and typo matching."""

    def __init__(self, path: Path, data):
        self.path = Path(path).resolve()
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError(f"FAQ nội dung phải là một mảng JSON: {self.path}")
        self.items: dict[str, dict] = {}
        self.synonym_items: dict[str, list[dict]] = {}
        for index, item in enumerate(payload):
            if not isinstance(item, dict) or set(item) != {"question", "answer", "source", "source_ref"}:
                raise ValueError(f"FAQ #{index + 1} phải có question, answer, source, source_ref")
            question, answer = item["question"], item["answer"]
            links, source_refs = item["source"], item["source_ref"]
            if (not isinstance(question, str) or not question.strip() or
                    not isinstance(answer, str) or not answer.strip() or
                    not isinstance(links, list) or not links or
                    any(not self._is_official_url(link) for link in links) or
                    not isinstance(source_refs, list) or not source_refs or
                    any(not isinstance(source, str) or not source.strip() for source in source_refs)):
                raise ValueError(f"FAQ #{index + 1} có câu hỏi, trả lời hoặc nguồn không hợp lệ")
            key = _key(question)
            if not key or key in self.items:
                raise ValueError(f"FAQ #{index + 1} trùng câu hỏi sau chuẩn hóa")
            # Keep the original Data v4 evidence references for validation/audit,
            # but expose the clickable official links stored in `source` to chat.
            self._resolve_sources(source_refs, data)
            citations = self._resolve_link_sources(links, data)
            entry = {"question": question, "answer": answer,
                     "sources": citations, "source_file": self.path.name}
            self.items[key] = entry
            synonym_key = _synonym_key(key)
            self.synonym_items.setdefault(synonym_key, []).append(entry)

    @staticmethod
    def _is_official_url(value: object) -> bool:
        if not isinstance(value, str) or not value.strip():
            return False
        parsed = urlsplit(value)
        host = (parsed.hostname or "").lower()
        return (parsed.scheme == "https" and
                (host == "vinfastauto.com" or host.endswith(".vinfastauto.com")))

    @staticmethod
    def _resolve_link_sources(links: list[str], data) -> list[dict]:
        registry_by_url = {
            source.get("url"): source_id
            for source_id, source in data.sources.items()
            if source.get("url")
        }
        citations: list[dict] = []
        seen: set[str] = set()
        for url in links:
            if url in seen:
                continue
            seen.add(url)
            source_id = registry_by_url.get(url)
            if source_id:
                citations.append(data.cite(source_id))
                continue
            parsed = urlsplit(url)
            stable_id = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
            citations.append({"source_id": f"faq_link:{stable_id}", "title": url, "url": url})
        return citations

    @staticmethod
    def _resolve_sources(sources: list[str], data) -> list[dict]:
        resolved: list[dict] = []
        seen: set[str] = set()
        policies = {item.get("policy_id"): item for item in data.policies}
        for reference in sources:
            base, _, fragment = reference.partition("#")
            source_ids: list[str] = []
            if base == "data_v4/sources/source_registry.json":
                if fragment in data.sources:
                    source_ids = [fragment]
            elif base == "data_v4/policies/policies.json":
                policy = policies.get(fragment)
                if policy:
                    source_ids = list(policy.get("source_refs") or [])
            elif base.startswith("data_v4/rag/"):
                local = (data.root.parent / base).resolve()
                try:
                    local.relative_to(data.root.parent.resolve())
                except ValueError as exc:
                    raise ValueError(f"Nguồn FAQ nằm ngoài Data v4: {reference}") from exc
                if not local.is_file():
                    raise ValueError(f"Không tìm thấy nguồn FAQ: {reference}")
                rag_path = base.removeprefix("data_v4/rag/")
                source_ids = [source_id for chunk in data.rag
                              if chunk.get("path") == rag_path
                              for source_id in chunk.get("source_ids", [])]
            else:
                raise ValueError(f"Định dạng nguồn FAQ không được hỗ trợ: {reference}")
            if not source_ids or any(source_id not in data.sources for source_id in source_ids):
                raise ValueError(f"Không ánh xạ được nguồn FAQ vào registry Data v4: {reference}")
            for source_id in source_ids:
                if source_id not in seen:
                    seen.add(source_id)
                    resolved.append(data.cite(source_id))
        return resolved

    def match(self, question: str, slots: dict) -> dict | None:
        """Match exact text, known phrase synonyms, then one safe typo.

        Fuzzy recovery requires the same token count and exactly one content
        word with a one-character edit. If multiple FAQ questions qualify, the
        query is ambiguous and deliberately falls through to the normal chat.
        """
        if slots.get("explicit_vehicles"):
            return None
        key = _key(question)
        if not key:
            return None
        exact = self.items.get(key)
        if exact:
            return {**exact, "match_type": "exact"}

        synonym_key = _synonym_key(key)
        synonym_matches = self.synonym_items.get(synonym_key, [])
        unique_matches = {entry["question"]: entry for entry in synonym_matches}
        if len(unique_matches) == 1:
            return {**next(iter(unique_matches.values())), "match_type": "synonym"}
        if len(unique_matches) > 1:
            return None

        query_tokens = synonym_key.split()
        typo_matches: list[dict] = []
        for candidate_key, entry in self.items.items():
            candidate_tokens = _synonym_key(candidate_key).split()
            if len(query_tokens) != len(candidate_tokens):
                continue
            different = [(query_token, candidate_token)
                         for query_token, candidate_token in zip(query_tokens, candidate_tokens)
                         if query_token != candidate_token]
            if len(different) == 1 and _one_typo(*different[0]):
                typo_matches.append(entry)

        unique_typo_matches = {entry["question"]: entry for entry in typo_matches}
        if len(unique_typo_matches) != 1:
            return None
        return {**next(iter(unique_typo_matches.values())), "match_type": "typo"}
