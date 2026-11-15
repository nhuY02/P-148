"""Tunable heuristics for the standalone CLI; no product facts live here."""
from __future__ import annotations

import os


def number(name: str, default: float, lower: float, upper: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        result = float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} phải là số") from exc
    if not lower <= result <= upper:
        raise ValueError(f"{name} phải nằm trong [{lower}, {upper}]")
    return result


def integer(name: str, default: int, lower: int, upper: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        result = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} phải là số nguyên") from exc
    if not lower <= result <= upper:
        raise ValueError(f"{name} phải nằm trong [{lower}, {upper}]")
    return result
