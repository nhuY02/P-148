"""Shared, data-driven vehicle-name resolution; fuzzy matches are suggestions only."""
import re
import unicodedata
from difflib import get_close_matches


def normalized_name(text):
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFD", text.casefold())
    text = "".join(char for char in text if unicodedata.category(char) != "Mn").replace("đ", "d")
    return " ".join(text.split())


def model_name(text):
    """The optional brand prefix does not distinguish a model or its variant."""
    return re.sub(r"^vinfast(?:\s+|$)", "", normalized_name(text)).strip()


def resolve_vehicle(query, rows):
    """Return an exact/unambiguous row or candidate names requiring confirmation.

    Rows supply vehicle_id, name, and optional aliases. IDs and canonical names
    take precedence over aliases. No fuzzy candidate is ever auto-selected.
    """
    query_id, query_name = normalized_name(query), model_name(query)
    if not query_name:
        return None, []
    rows = list(rows)
    canonical = [(row, model_name(row["name"])) for row in rows]
    aliases = [(row, model_name(alias)) for row in rows
               for alias in (row.get("aliases") or []) if isinstance(alias, str) and model_name(alias)]

    def result(matches):
        unique = {row["vehicle_id"]: row for row in matches}
        values = list(unique.values())
        return (values[0] if len(values) == 1 else None), [row["name"] for row in values]

    for matches in (
        [row for row in rows if normalized_name(row["vehicle_id"]) == query_id],
        [row for row, name in canonical if name == query_name],
        [row for row, alias in aliases if alias == query_name],
    ):
        if matches:
            return result(matches)
    partial = [row for row, name in canonical if query_name in name]
    if partial:
        return result(partial)
    by_name = {}
    for row, name in [*canonical, *aliases]:
        by_name.setdefault(name, []).append(row)
    nearby = get_close_matches(query_name, list(by_name), n=3, cutoff=.55)
    _, candidates = result([row for name in nearby for row in by_name[name]])
    return None, candidates[:3]
