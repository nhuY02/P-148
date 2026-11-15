"""Read-only lead aggregates; approval/receipt never counts as a completed sale."""

from datetime import UTC, date, datetime, time, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.persistence import LeadRow
from app.tools.catalog import catalog

VIETNAM = timezone(timedelta(hours=7))
KINDS = ("deposit", "installment", "purchase_advice", "other")
STATUSES = ("pending_review", "needs_info", "confirmed", "approved", "rejected", "other")


def date_window(days=30, start_date=None, end_date=None, *, now=None):
    if bool(start_date) != bool(end_date):
        raise ValueError("Chị chọn đầy đủ ngày bắt đầu và ngày kết thúc nhé.")
    today = (now or datetime.now(UTC)).astimezone(VIETNAM).date()
    end = end_date or today
    start = start_date or end - timedelta(days=days - 1)
    length = (end - start).days + 1
    if not 1 <= length <= 366:
        raise ValueError("Ngày kết thúc phải từ ngày bắt đầu, với khoảng thống kê tối đa 366 ngày.")
    # These columns store UTC as timestamp-without-time-zone in both databases.
    try:
        first = datetime.combine(start, time.min, VIETNAM).astimezone(UTC).replace(tzinfo=None)
        stop = datetime.combine(end + timedelta(days=1), time.min, VIETNAM).astimezone(UTC).replace(tzinfo=None)
    except OverflowError as error:
        raise ValueError("Khoảng ngày nằm ngoài phạm vi lịch được hỗ trợ.") from error
    return start, end, first, stop


def business_overview(db: Session, *, days=30, start_date: date | None = None, end_date: date | None = None):
    start, end, first, stop = date_window(days, start_date, end_date)
    predicates = (LeadRow.created_at >= first, LeadRow.created_at < stop)
    count, customers = (
        db.query(func.count(LeadRow.id), func.count(func.distinct(LeadRow.user_id))).filter(*predicates).one()
    )
    if db.get_bind().dialect.name == "postgresql":
        local_day = func.date(func.timezone("Asia/Ho_Chi_Minh", func.timezone("UTC", LeadRow.created_at)))
    else:
        local_day = func.date(LeadRow.created_at, "+7 hours")
    grouped = (
        db.query(local_day, LeadRow.kind, func.count(LeadRow.id))
        .filter(*predicates)
        .group_by(local_day, LeadRow.kind)
        .all()
    )
    daily = {}
    cursor = start
    while cursor <= end:
        daily[cursor.isoformat()] = {"date": cursor.isoformat(), **dict.fromkeys(KINDS, 0), "total": 0}
        cursor += timedelta(days=1)
    totals = dict.fromkeys(KINDS, 0)
    for day, kind, amount in grouped:
        key = day.isoformat() if isinstance(day, date) else str(day)
        category = kind if kind in KINDS else "other"
        daily[key][category] += amount
        daily[key]["total"] += amount
        totals[category] += amount
    statuses = dict.fromkeys(STATUSES, 0)
    for status, amount in db.query(LeadRow.status, func.count(LeadRow.id)).filter(*predicates).group_by(LeadRow.status):
        statuses[status if status in statuses else "other"] += amount
    ranked = (
        db.query(LeadRow.vehicle_id, func.count(LeadRow.id).label("amount"))
        .filter(*predicates)
        .group_by(LeadRow.vehicle_id)
        .order_by(func.count(LeadRow.id).desc(), LeadRow.vehicle_id)
        .limit(5)
        .all()
    )
    # Catalog failure must not erase business counts or label an old ID as a new model.
    try:
        names = {row["vehicle_id"]: row["name"] for row in catalog()}
    except (OSError, ValueError, KeyError):
        names = {}
    vehicles = [
        {"vehicle_id": identity, "name": names.get(identity, "Mẫu xe không còn trong danh mục"), "count": amount}
        for identity, amount in ranked
    ]
    return {
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "timezone": "Asia/Ho_Chi_Minh",
        "summary": {"requests": count, "customers": customers, **totals},
        "daily": list(daily.values()),
        "statuses": [{"status": key, "count": value} for key, value in statuses.items() if key != "other" or value],
        "vehicles": vehicles,
        "other_vehicle_requests": count - sum(row["count"] for row in vehicles),
        "generated_at": datetime.now(UTC).isoformat(),
    }
