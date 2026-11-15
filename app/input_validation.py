"""Supported input ranges, shared with the web UI; not commercial policies."""
import json
import math
from pathlib import Path

LIMITS = json.loads(Path(__file__).with_name("input_limits.json").read_text(encoding="utf-8"))


def bounded_number(label, value, maximum, *, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError(f"{label} phải là số hữu hạn.")
    if value < 0 or (not allow_zero and value == 0) or value > maximum:
        lower = "từ 0" if allow_zero else "lớn hơn 0"
        raise ValueError(f"{label} phải {lower} và không vượt {maximum:,.0f} trong phạm vi công cụ hỗ trợ.")
    return value


def input_warnings(*, daily_km=None, electricity=None, gasoline=None, consumption=None, income=None):
    warnings = []
    for value, key, text in (
        (daily_km, "daily_km_warn", "Quãng đường mỗi ngày khá cao. Vui lòng kiểm tra có nhầm km/ngày với km/tháng không; có thể cần sạc bổ sung trong ngày."),
        (electricity, "electricity_price_warn", "Giá điện tự nhập khá cao. Vui lòng kiểm tra đơn vị VND/kWh."),
        (gasoline, "gasoline_price_warn", "Giá xăng tự nhập khá cao. Vui lòng kiểm tra đơn vị VND/lít."),
        (consumption, "gas_consumption_warn", "Mức tiêu hao xăng tự nhập khá cao. Vui lòng kiểm tra đơn vị lít/100 km."),
        (income, "income_warn", "Thu nhập tự khai khá cao. Vui lòng kiểm tra số tiền theo tháng và đơn vị VND trước khi gửi."),
    ):
        if value is not None and value > LIMITS[key]:
            warnings.append(text)
    return warnings
