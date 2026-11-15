"""Trusted per-turn clock, localized to Vietnam; never inferred by the model."""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo
import re

VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")
_TURN_TIME = ContextVar("advisor_turn_time", default=None)


def make_snapshot(now=None):
    instant = now or datetime.now(UTC)
    if instant.tzinfo is None:
        raise ValueError("clock_requires_timezone")
    local = instant.astimezone(VIETNAM)
    return {"source": "server_clock", "timezone": "Asia/Ho_Chi_Minh",
            "now": local.isoformat(), "today": local.date().isoformat(),
            "yesterday": (local.date() - timedelta(days=1)).isoformat(),
            "tomorrow": (local.date() + timedelta(days=1)).isoformat()}


def current_time():
    return _TURN_TIME.get() or make_snapshot()


@contextmanager
def turn_time(now=None):
    token = _TURN_TIME.set(make_snapshot(now))
    try:
        yield current_time()
    finally:
        _TURN_TIME.reset(token)


def parse_date(value):
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def display_date(value):
    parsed = parse_date(value)
    return parsed.strftime("%d/%m/%Y") if parsed else None


def assess_period(start, end, today):
    lower, upper, as_of = parse_date(start), parse_date(end), parse_date(today)
    status = "unknown"
    if as_of and lower and upper and lower > upper:
        status = "invalid"
    elif as_of and lower and as_of < lower:
        status = "future"
    elif as_of and upper and as_of > upper:
        status = "expired"
    elif as_of and lower and upper:
        status = "within_declared_period"
    return {"as_of_date": today, "effective_from": start if lower else None,
            "effective_to": end if upper else None, "status": status}


def annotate_periods(value):
    """Add server-computed validity to structured dated evidence without mutation."""
    if isinstance(value, list):
        return [annotate_periods(item) for item in value]
    if not isinstance(value, dict):
        return value
    result = {key: annotate_periods(item) for key, item in value.items()}
    if "as_of_date" not in value and (parse_date(value.get("effective_from")) or parse_date(value.get("effective_to"))):
        result["temporal_validity"] = assess_period(value.get("effective_from"), value.get("effective_to"), current_time()["today"])
    return result


def date_reply(request):
    clock = current_time()
    if request == "now":
        local = datetime.fromisoformat(clock["now"])
        return f"Hiện tại là {local:%H:%M}, ngày {local:%d/%m/%Y}, theo giờ Việt Nam (UTC+7)."
    label = {"today": "Hôm nay", "yesterday": "Hôm qua", "tomorrow": "Ngày mai"}[request]
    day = date.fromisoformat(clock[request])
    weekday = ("thứ Hai", "thứ Ba", "thứ Tư", "thứ Năm", "thứ Sáu", "thứ Bảy", "Chủ nhật")[day.weekday()]
    return f"{label} là {weekday}, ngày {day:%d/%m/%Y}, theo giờ Việt Nam (UTC+7)."


def mask_clock_values(text):
    """Exempt only full correct clock dates/times, not arbitrary product numbers."""
    clock = current_time()
    values = [clock[key] for key in ("today", "yesterday", "tomorrow")]
    values += [display_date(value) for value in values]
    values += [datetime.fromisoformat(clock["now"]).strftime("%H:%M")]
    values += ["UTC+7"]
    for value in values:
        text = re.sub(r"(?<![\w])" + re.escape(value) + r"(?![\w])", "[server clock]", text)
    return text
