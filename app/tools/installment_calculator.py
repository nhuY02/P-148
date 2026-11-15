"""Deterministic installment estimates; never an approval or credit offer."""

from __future__ import annotations

import math
from typing import Any
from app.input_validation import LIMITS, bounded_number


def _number(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} phải là số hữu hạn.")
    return float(value)


def calculate_installment(
    *,
    vehicle_price_vnd: float,
    down_payment_vnd: float,
    months: int,
    annual_interest_rate_percent: float,
) -> dict[str, Any]:
    """Calculate equal monthly payments with a fixed monthly rate.

    The interest rate is an explicit simulation assumption. The result excludes
    fees, insurance, and lender-specific rounding or eligibility rules.
    """
    price = _number("vehicle_price_vnd", vehicle_price_vnd)
    bounded_number("Giá xe (VND)", price, LIMITS["vehicle_price_max"])
    down = _number("down_payment_vnd", down_payment_vnd)
    annual_rate = _number("annual_interest_rate_percent", annual_interest_rate_percent)
    if price <= 0:
        raise ValueError("vehicle_price_vnd phải lớn hơn 0.")
    if down < 0 or down >= price:
        raise ValueError("down_payment_vnd phải từ 0 đến thấp hơn giá xe.")
    if isinstance(months, bool) or not isinstance(months, int) or not 6 <= months <= 60:
        raise ValueError("months phải là số nguyên từ 6 đến 60.")
    if not 0 <= annual_rate <= 40:
        raise ValueError("annual_interest_rate_percent phải từ 0 đến 40.")

    principal = price - down
    monthly_rate = annual_rate / 1200
    if monthly_rate == 0:
        payment_unrounded = principal / months
    else:
        payment_unrounded = principal * monthly_rate / (1 - (1 + monthly_rate) ** (-months))
    monthly_payment = round(payment_unrounded)
    financed_total = round(payment_unrounded * months)
    total_repayment = round(down + payment_unrounded * months)
    return {
        "vehicle_price_vnd": round(price),
        "down_payment_vnd": round(down),
        "principal_vnd": round(principal),
        "months": months,
        "annual_interest_rate_percent": annual_rate,
        "monthly_payment_vnd": monthly_payment,
        "financed_repayment_vnd": financed_total,
        "total_repayment_vnd": total_repayment,
        "total_interest_vnd": round(financed_total - principal),
        "is_estimate": True,
        "approval_status": "not_assessed",
        "requires_provider_confirmation": True,
        "assumptions": [
            "Lãi suất cố định chia theo tháng; khoản góp đều theo công thức niên kim.",
            "Số tiền hiển thị làm tròn tới đồng; lịch trả thực tế có thể điều chỉnh kỳ cuối.",
            "Chưa gồm phí, bảo hiểm, điều kiện xét duyệt hoặc ưu đãi từ bên cho vay.",
        ],
        "not_a_credit_offer": True,
    }
