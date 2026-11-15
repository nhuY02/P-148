"""Curated social answers and exact alias lookup for the CLI."""
from __future__ import annotations

import json
import re
from pathlib import Path

from data_source import fold


def normalize(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", fold(text).lower()))


class SocialFAQ:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        if (not isinstance(payload, dict) or payload.get("schema_version") != 1
                or not isinstance(payload.get("entries"), list)):
            raise ValueError("invalid social FAQ document")
        self.entries: list[dict] = []
        self._by_question: dict[str, dict] = {}
        keys: set[str] = set()
        for raw in payload["entries"]:
            if (not isinstance(raw, dict) or
                    set(raw) != {"key", "category", "canonical_question", "aliases", "answer"}):
                raise ValueError("invalid social FAQ entry")
            key, question, answer, aliases = (raw["key"], raw["canonical_question"],
                                                raw["answer"], raw["aliases"])
            if (not isinstance(key, str) or not key or key in keys or
                    not isinstance(question, str) or not question.strip() or
                    not isinstance(answer, str) or not answer.strip() or
                    not isinstance(aliases, list) or
                    any(not isinstance(alias, str) or not alias.strip() for alias in aliases)):
                raise ValueError("invalid social FAQ fields")
            keys.add(key)
            entry = {"key": key, "category": raw["category"],
                     "canonical_question": question, "aliases": aliases,
                     "answer": answer}
            for phrase in [question, *aliases]:
                normalized = normalize(phrase)
                if not normalized or normalized in self._by_question:
                    raise ValueError("blank or duplicate normalized social FAQ question")
                self._by_question[normalized] = entry
            self.entries.append(entry)

    def exact(self, message: str) -> dict | None:
        return self._by_question.get(normalize(message))
