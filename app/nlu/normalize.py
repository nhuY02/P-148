import re
import unicodedata

ENGLISH_MARKERS = {
    "what",
    "how",
    "compare",
    "hello",
    "hi",
    "thanks",
    "thank",
    "please",
    "where",
    "price",
    "range",
    "color",
    "colour",
    "warranty",
    "speed",
    "installment",
    "installments",
    "battery",
    "gasoline",
    "gas",
    "dealer",
    "model",
    "information",
    "does",
    "is",
    "can",
    "want",
    "my",
    "i",
    "find",
    "where",
    "near",
}


def strip_diacritics(text: str) -> str:
    text = unicodedata.normalize("NFD", text)
    return "".join(c for c in text if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D")


def normalize(text: str) -> dict:
    # Preserve the exact user message for Jev/LLM and later clarification context.
    original = text
    clean = re.sub(r"\s+", " ", original.strip().lower())
    plain = re.sub(r"\s+", " ", strip_diacritics(clean).lower())
    return {"original": original, "normalized": clean, "plain": plain, "numbers": re.findall(r"\d+(?:[.,]\d+)*", clean)}


def is_english(text: str) -> bool:
    lower = text.lower()
    if any(c in lower for c in "đăâêôơư") or any(unicodedata.category(c) == "Mn" for c in unicodedata.normalize("NFD", lower)):
        return False
    words = set(re.findall(r"[a-z]+", strip_diacritics(lower)))
    return bool(words & ENGLISH_MARKERS)


def parse_amounts(text: str) -> tuple[float | None, float | None]:
    t = strip_diacritics(text.lower())
    km = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:km|cay)\b", t)
    budget = None
    m = re.search(r"(\d{1,3}(?:[.,]\d{3})+)(?:\s*(?:vnd|dong))?", t)
    if m and len(re.sub(r"\D", "", m.group(1))) >= 6:
        budget = int(re.sub(r"\D", "", m.group(1))) / 1_000_000
    else:
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:trieu|tr|million|m)\s*(ruoi)?", t)
        if m:
            budget = float(m.group(1).replace(",", ".")) + (0.5 if m.group(2) else 0)
    return budget, float(km.group(1).replace(",", ".")) if km else None
