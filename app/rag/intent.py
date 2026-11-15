"""Deterministic intent checks shared by retrieval and its Evidence adapter."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum


def folded(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold()) if unicodedata.category(c) != "Mn").replace(
        "đ", "d"
    )


def semantic_text(text: str) -> str:
    """One contextual DC interpretation for structured and RAG paths."""
    text = folded(text)
    text = re.sub(r"\bko\b", "khong", text)

    def interpret(match):
        left, right = text[: match.start()], text[match.end() :]
        technical = re.search(r"\b(?:sac|sac nhanh|nguon|charging|fast)\s*$", left) or re.match(
            r"\s*(?:fast|charging)\b", right
        )
        permission = re.match(r"\s*(?:khong|k|chu|tu\s+(?:sua|lam))\b", right)
        return "dc" if technical or not permission else "duoc"

    return re.sub(r"\b(?:dc|đc)\b", interpret, text)


class ProcedureKind(StrEnum):
    TOPIC = "topic"
    GUIDANCE = "guidance"
    SEQUENCE = "sequence"


@dataclass(frozen=True)
class ProcedureIntent:
    kind: ProcedureKind
    operation: str | None = None


def classify_procedure_intent(query: str) -> ProcedureIntent:
    text = semantic_text(query)
    pairing = re.search(r"\b(?:app|ung dung|bluetooth)\b", text) and re.search(
        r"\b(?:ket noi|ghep doi|pair\w*|setup)\b", text
    )
    fire = re.search(r"\b(?:chua chay|dap (?:lua|dam chay)|extinguish\w*)\b", text)
    sequence = re.search(r"\b(?:(?:cac|tung|nhung) buoc|quy trinh|thao tac|procedure|steps|cach lam)\b", text)
    guidance = re.search(
        r"\b(?:phai lam gi|nen (?:lam gi|xu ly)|xu ly (?:sao|the nao)|huong dan|cach|lam sao|phai lam|the nao)\b", text
    )
    information = re.search(r"\b(?:thong tin|du lieu|cho (?:toi )?biet|toi muon biet)\b", text)
    # A connectivity inventory is not a request to perform pairing. Explicit
    # steps/how-to retain their procedural requirements, even with 'information'.
    explicit_pairing = re.search(r"\b(?:ghep doi|pair\w*|setup)\b", text)
    if information and not (sequence or guidance or explicit_pairing):
        pairing = False
    if pairing or sequence or (fire and guidance):
        return ProcedureIntent(ProcedureKind.SEQUENCE, "pairing" if pairing else "firefighting" if fire else None)
    return ProcedureIntent(ProcedureKind.GUIDANCE if guidance else ProcedureKind.TOPIC)


def procedure_operation(query: str) -> str | None:
    intent = classify_procedure_intent(query)
    return intent.operation or ("procedure" if intent.kind == ProcedureKind.SEQUENCE else None)


def supports_procedure(query: str, content: str) -> bool:
    intent = classify_procedure_intent(query)
    if intent.kind == ProcedureKind.TOPIC:
        return True
    body = folded("\n".join(line for line in content.splitlines() if not line.lstrip().startswith("#")))
    # Headings, a feature inventory, and warnings about absent instructions do
    # not establish a sequence of actions. Require actual body steps.
    steps = re.findall(r"(?:^|\n)\s*(?:\d+[.)]|buoc\s+\d+\s*[:.)-])\s*([^\n]+)", body)
    steps += re.findall(r"\b(?:dau tien|tiep theo|sau do|cuoi cung)\b\s*([^.!?]+)", body)
    action_pattern = r"\b(?:kiem tra|thao|lap|chon|nhan|ngung|dung|tranh|lien he|roi|ket noi|ghep doi|dap|pair\w*|setup|check|press)\b"
    if intent.kind == ProcedureKind.GUIDANCE:
        # An actionable paragraph can answer general guidance, but an inventory
        # or statement that instructions are missing cannot prove an operation.
        # Evaluate sentences independently: an explicit 'stop and contact
        # service' instruction remains usable beside a disclaimer about absent
        # self-repair steps. The disclaimer itself supplies no action evidence.
        return any(
            re.search(action_pattern, sentence)
            and not re.search(r"\bkhong (?:cung cap|co) (?:quy trinh|huong dan)\b", sentence)
            for sentence in re.split(r"[.!?\n]+", body)
        )
    if len(steps) < 2:
        return False
    actions = " ".join(steps)
    if not all(re.search(action_pattern, step) for step in steps):
        return False
    pattern = {
        "pairing": r"\b(?:ket noi|ghep doi|pair\w*|setup)\b",
        "firefighting": r"\b(?:chua chay|dap lua|extinguish\w*)\b",
    }.get(intent.operation)
    if pattern:
        if not re.search(pattern, actions) or re.search(r"\bkhong\b[^.!?]{0,180}" + pattern, actions):
            return False
    return True


class NumericRole(StrEnum):
    CLAIM = "claim"
    CONTEXT = "context"


@dataclass(frozen=True)
class NumericMention:
    start: int
    end: int
    value: str
    unit: str | None
    role: NumericRole


def storage_scenario(text: str) -> bool:
    return bool(re.search(r"\b(?:bao quan|luu tru|storage|khong (?:su dung|dung|chay)|nghi di xe|de xe|xe de)\b", text))


def classify_numeric_roles(query: str) -> list[NumericMention]:
    text = semantic_text(query)
    mentions = []
    for m in re.finditer(r"\b\d+(?:[.,]\d+)*\b", text):
        unit = re.match(r"\s*(km|kwh|kw|w|v|vnd|dong|trieu|gio|tieng|hours?|pin|ngay|thang|nam|%)\b", text[m.end() :])
        u = unit.group(1) if unit else None
        clause = re.split(r"[;.!?]", text[: m.start()])[-1] + text[m.start() :].split(";")[0]
        context = storage_scenario(clause) and u in {"ngay", "thang", "nam"}
        if (
            u == "km"
            and re.search(r"\bda (?:di|chay)\b", clause)
            and not re.search(r"\b(?:quang duong|bao xa|range)\b", clause)
        ):
            context = True
        mentions.append(
            NumericMention(m.start(), m.end(), m.group(), u, NumericRole.CONTEXT if context else NumericRole.CLAIM)
        )
    return mentions


def retrieval_query(query: str) -> str:
    """Scenario quantities constrain context, measurements constrain facts."""
    text = semantic_text(query)
    mentions = classify_numeric_roles(query)
    context = [m for m in mentions if m.role == NumericRole.CONTEXT]
    if not context:
        return query
    if storage_scenario(text) and not any(m.role == NumericRole.CLAIM and m.unit for m in mentions):
        # Project the recognized non-use scenario onto its corpus topic. No
        # duration, storage percentage, or other canonical fact is invented.
        return (
            "bao quan pin lau ngay"
            if not re.search(r"\b(?:bao quan|luu tru|storage)\b", text)
            else re.sub(r"\b\d+(?:[.,]\d+)?\s*(?:ngay|thang|nam)\b", " ", text)
        )
    for m in reversed(context):
        text = text[: m.start] + " " * (m.end - m.start) + text[m.end :]
    return text


def classify_applicability_intent(query: str) -> str | None:
    text = semantic_text(query)
    for clause in re.split(r"[,;.!?]|\bva\b", text):
        domain = (
            "battery_swap"
            if re.search(r"\b(?:doi pin|swap)\b", clause)
            else "battery_rental"
            if re.search(r"\b(?:thue pin|rental)\b", clause)
            else None
        )
        if domain and re.search(r"\b(?:ap dung|ho tro|duoc|co the|danh cho|su dung|dung dich vu|xe nay)\b", clause):
            return domain
    return None


def numeric_literals(query: str, informative_terms: set[str], *, bound_battery_count: int | None = None) -> set[str]:
    """Whole measurements, including single digits and decimals, need proof."""
    literals = set()
    for mention in classify_numeric_roles(query):
        if mention.role == NumericRole.CONTEXT:
            continue
        value, unit = mention.value, mention.unit
        if unit == "pin" and value == str(bound_battery_count):
            continue  # The explicit canonical configuration already proves count.
        if unit or value in informative_terms:
            literals.add(value)
    return literals


def supports_numbers(content: str, numbers: set[str]) -> bool:
    body = " ".join(line for line in content.splitlines() if not line.lstrip().startswith("#"))
    return all(re.search(r"(?<![\w.,])" + re.escape(number) + r"(?![\w.,])", body) for number in numbers)
