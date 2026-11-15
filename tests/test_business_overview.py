"""Real admin requests and database aggregates using a separate in-memory DB."""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.main import app
from app.persistence import Base, LeadRow, UserRow
from app.services.auth import create_access_token, register_access_session
from app.services.business_analytics import date_window


@pytest.fixture
def setup():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine)

    def override():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override
    actors = {}
    for role in ["customer", "staff", "admin"]:
        uid = uuid4().hex
        token, _ = create_access_token(uid, uid + "@example.test", role)
        with sessions.begin() as db:
            db.add(UserRow(id=uid, email=uid + "@example.test", role=role, hashed_password="unused"))
            register_access_session(token, db)
        actors[role] = (uid, {"Authorization": "Bearer " + token})
    with TestClient(app) as client:
        yield client, sessions, actors
    app.dependency_overrides.pop(get_db, None)
    engine.dispose()


def seed(sessions, uid, stamp, *, kind="deposit", status="pending_review", vehicle="vinfast-amio-s2"):
    with sessions.begin() as db:
        db.add(
            LeadRow(
                id=uuid4().hex,
                user_id=uid,
                vehicle_id=vehicle,
                created_at=datetime.fromisoformat(stamp),
                kind=kind,
                status=status,
            )
        )


def read(client, actors, query):
    return client.get("/api/v1/admin/business-overview?" + query, headers=actors["admin"][1])


@pytest.mark.parametrize("role,status", [(None, 401), ("customer", 403), ("staff", 403), ("admin", 200)])
def test_admin_only(setup, role, status):
    client, _, actors = setup
    response = client.get("/api/v1/admin/business-overview", headers=actors[role][1] if role else {})
    assert response.status_code == status


@pytest.mark.parametrize("days", [7, 30])
def test_explicit_preset_query_from_browser(setup, days):
    client, _, actors = setup
    response = read(client, actors, f"days={days}")
    assert response.status_code == 200, response.json()
    assert len(response.json()["daily"]) == days


def test_vietnam_midnight_boundaries_and_zero_days(setup):
    client, sessions, actors = setup
    uid = actors["customer"][0]
    seed(sessions, uid, "2026-10-19T16:59:59")  # 19/10 in Vietnam: excluded
    seed(sessions, uid, "2026-10-19T17:00:00")  # 20/10 midnight: included
    seed(sessions, uid, "2026-10-20T16:59:59", kind="installment", status="approved")
    seed(sessions, uid, "2026-10-21T17:00:00")  # 22/10 midnight: excluded
    response = read(client, actors, "start_date=2026-10-20&end_date=2026-10-21")
    assert response.status_code == 200
    data = response.json()
    assert data["summary"]["requests"] == 2
    assert data["summary"]["customers"] == 1
    assert data["summary"]["deposit"] == data["summary"]["installment"] == 1
    assert [row["total"] for row in data["daily"]] == [2, 0]
    assert sum(row["count"] for row in data["statuses"]) == 2
    assert sum(row["count"] for row in data["vehicles"]) == 2
    assert "success" not in data and "revenue" not in data
    assert "Amio S2" in data["vehicles"][0]["name"]


def test_current_status_and_distinct_customers_are_not_completed_sales(setup):
    client, sessions, actors = setup
    for status in ["pending_review", "confirmed", "approved", "needs_info", "rejected"]:
        seed(sessions, actors["customer"][0], "2026-10-20T00:00:00", status=status)
    result = read(client, actors, "start_date=2026-10-20&end_date=2026-10-20").json()
    assert result["summary"]["requests"] == 5 and result["summary"]["customers"] == 1
    assert all(row["count"] == 1 for row in result["statuses"])


def test_top_five_and_remaining_counts_preserve_totals(setup):
    client, sessions, actors = setup
    for i in range(7):
        for _ in range(i + 1):
            seed(sessions, actors["customer"][0], "2026-10-20T00:00:00", vehicle=f"old-vehicle-{i}", kind="legacy_kind")
    result = read(client, actors, "start_date=2026-10-20&end_date=2026-10-20").json()
    assert result["summary"]["requests"] == result["summary"]["other"] == 28
    assert [row["count"] for row in result["vehicles"]] == [7, 6, 5, 4, 3]
    assert result["other_vehicle_requests"] == 3
    assert result["daily"][0]["other"] == 28


def test_empty_report_has_five_statuses_and_complete_date_axis(setup):
    client, _, actors = setup
    result = read(client, actors, "start_date=2026-10-01&end_date=2026-10-07").json()
    assert len(result["daily"]) == 7 and all(row["total"] == 0 for row in result["daily"])
    assert result["summary"]["requests"] == 0 and result["vehicles"] == []
    assert len(result["statuses"]) == 5


@pytest.mark.parametrize(
    "query",
    [
        "days=8",
        "start_date=2026-10-20",
        "end_date=2026-10-20",
        "start_date=2026-10-22&end_date=2026-10-20",
        "start_date=2024-01-01&end_date=2026-10-20",
        "start_date=bad&end_date=2026-10-20",
        "start_date=9999-12-31&end_date=9999-12-31",
        "start_date=0001-01-01&end_date=0001-01-01",
    ],
)
def test_invalid_periods(setup, query):
    client, _, actors = setup
    assert read(client, actors, query).status_code == 422


def test_presets_use_vietnam_calendar_and_include_today():
    start, end, first, stop = date_window(7, now=datetime(2026, 10, 19, 18, tzinfo=UTC))
    assert (start, end) == (date(2026, 10, 14), date(2026, 10, 20))
    assert first == datetime(2026, 10, 13, 17)
    assert stop == datetime(2026, 10, 20, 17)
