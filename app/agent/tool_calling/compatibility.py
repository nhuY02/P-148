"""Project successful tool data into existing frontend/session contracts."""
import re

from app.tools import catalog
from .facts import factual_payload


def mentioned_vehicle_ids(answer):
    """Match complete catalog names, preferring the longest name at each position.

    Use the whole catalog so Amio S2 cannot accidentally select an Amio card
    even if Amio S2 was absent from the tool's candidate list.
    """
    names = {}
    for row in catalog.catalog():
        name = catalog.plain(row["name"]).strip()
        short = re.sub(r"^vinfast\s+", "", name)
        names[name] = row["vehicle_id"]
        names[short] = row["vehicle_id"]
    if not names:
        return set()
    # An unknown code suffix such as "Amio S200" must not fall back to Amio.
    pattern = (r"(?<!\w)(?:" + "|".join(re.escape(name) for name in sorted(names, key=len, reverse=True))
               + r")(?!\w)(?!\s+[a-z]+\d\w*\b)")
    text = re.sub(r"\s+", " ", catalog.plain(answer).replace("*", "").replace("`", ""))
    return {names[match.group()] for match in re.finditer(pattern, text)}


def presentation(invocations, *, suppress_cards=False, answer_text=None):
    models, cards, sources = [], [], []
    seen_sources, seen_cards = set(), set()
    mentioned = mentioned_vehicle_ids(answer_text) if answer_text is not None else None

    def walk(value, show_cards):
        if isinstance(value, list):
            for item in value:
                walk(item, show_cards)
        elif isinstance(value, dict):
            for ref in [value.get("source"), *(value.get("sources") or [])]:
                if not isinstance(ref, dict):
                    continue
                record_id = ref.get("record_id") or ref.get("id")
                if ref.get("file") and record_id:
                    key = (ref["file"], record_id, ref.get("field"))
                    if key not in seen_sources:
                        seen_sources.add(key)
                        sources.append({"file": key[0], "record_id": key[1], "field": key[2]})
            name = value.get("name") or value.get("model_name")
            if isinstance(name, str):
                row, _ = catalog.match(name)
                if row:
                    selected = not show_cards or mentioned is None or row["vehicle_id"] in mentioned
                    if selected and row["name"] not in models:
                        models.append(row["name"])
                    if selected and show_cards and row["vehicle_id"] not in seen_cards:
                        seen_cards.add(row["vehicle_id"])
                        cards.append({"vehicle_id": row["vehicle_id"], "reasons": []})
            for key, child in value.items():
                if key != "raw":
                    walk(child, show_cards)

    # Lookup evidence and cards have different purposes. Finance and
    # calculation turns stay text-only even if they also look up a vehicle.
    supporting_tools = {"prepare_finance_options", "create_finance_request", "estimate_installment",
                        "compare_with_gasoline", "estimate_ownership_cost",
                        "handoff_to_human", "create_complaint_ticket", "find_showrooms"}
    suppress_cards = suppress_cards or any(item.get("tool_name") in supporting_tools for item in invocations)
    for invocation in invocations:
        tool = invocation.get("tool_name")
        show_cards = (tool in {"search_vehicles", "get_cheapest_vehicles", "list_vehicle_models"}
                      or (tool in {"get_vehicle", "compare_vehicles"}
                          and invocation.get("arguments", {}).get("show_vehicle_cards") is True))
        walk(factual_payload(invocation), show_cards and not suppress_cards)
    return models, cards, sources
