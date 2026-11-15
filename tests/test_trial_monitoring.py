"""Exercise real authenticated trial APIs against isolated test persistence."""
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.persistence import (AuditLogRow, LeadRow, SessionLocal, TrialEventRow, TrialFeedbackRow,
                             TrialParticipantRow, UserRow, init_db)
from app.services.auth import create_access_token, register_access_session


def actor(role="customer"):
    identity = uuid4().hex
    email = f"{identity}@example.test"
    token, _ = create_access_token(identity, email, role)
    with SessionLocal.begin() as db:
        db.add(UserRow(id=identity, email=email, role=role, hashed_password="unused"))
        register_access_session(token, db)
    return identity, email, {"Authorization": f"Bearer {token}"}


@pytest.fixture
def setup():
    init_db()
    with SessionLocal.begin() as db:
        for model in (TrialEventRow, TrialFeedbackRow, TrialParticipantRow):
            db.query(model).delete()
    admin = actor("admin")
    customer = actor()
    with TestClient(app) as client:
        yield client, admin, customer


def join(client, admin, customer):
    result = client.post("/api/v1/admin/trial/participants", headers=admin[2], json={"email": customer[1]})
    assert result.status_code == 200, result.text


def test_registration_automatically_enrolls_and_logs_once_without_admin_action(setup):
    client, admin, _ = setup
    body = {"email": f"ue{uuid4().hex[:15]}@gmail.com", "password": "TrialAccount123!", "full_name": "UE mới"}
    response = client.post("/api/v1/auth/register", json=body)
    assert response.status_code == 200, response.text
    user_id = response.json()["id"]
    with SessionLocal() as db:
        user = db.get(UserRow, user_id)
        participant = db.get(TrialParticipantRow, user_id)
        assert participant.active and participant.enrolled_at == user.created_at
        entry = db.query(AuditLogRow).filter_by(action="customer_registered", target_id=user_id).one()
        assert entry.actor_user_id == user_id and body["password"] not in entry.details
    report = client.get("/api/v1/admin/trial/report", headers=admin[2]).json()
    assert report["total"] == 1 and report["summary"]["used"] == 0
    assert report["participants"][0]["user_id"] == user_id
    logs = client.get("/api/v1/admin/logs", headers=admin[2]).json()["items"]
    assert any(row["action"] == "customer_registered" and row["target_id"] == user_id for row in logs)
    assert next(row for row in logs if row["target_id"] == user_id)["created_at"].endswith("+00:00")
    login = client.post("/api/v1/auth/login", json={"email": body["email"], "password": body["password"]})
    customer_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert client.get("/api/v1/trial/status", headers=customer_headers).json() == {"active": True}
    assert client.post("/api/v1/trial/events", headers=customer_headers, json=event()).status_code == 200
    assert client.post("/api/v1/auth/register", json=body).status_code == 409
    with SessionLocal() as db:
        assert db.query(TrialParticipantRow).count() == 1
        assert db.query(AuditLogRow).filter_by(action="customer_registered", target_id=user_id).count() == 1


def test_failed_registration_rolls_back_user_participant_and_audit(setup, monkeypatch):
    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session
    client, _, _ = setup
    email = f"ue{uuid4().hex[:15]}@gmail.com"
    def fail_commit(self):
        raise IntegrityError("forced QA commit failure", {}, Exception("failure"))
    monkeypatch.setattr(Session, "commit", fail_commit)
    with pytest.raises(IntegrityError):
        client.post("/api/v1/auth/register", json={"email": email, "password": "TrialAccount123!"})
    with SessionLocal() as db:
        assert db.query(UserRow).filter_by(email=email).count() == 0
        assert db.query(TrialParticipantRow).count() == 0


def test_admin_provisioned_internal_accounts_do_not_join_trial(setup):
    client, admin, _ = setup
    for role in ("staff", "admin"):
        response = client.post("/api/v1/admin/accounts", headers=admin[2], json={
            "email": f"{uuid4().hex}@company.example", "full_name": "Nội bộ", "role": role, "password": "InternalAccount123!"})
        assert response.status_code == 201
        with SessionLocal() as db:
            assert db.get(TrialParticipantRow, response.json()["id"]) is None


def event(name="home_view", identity=None):
    return {"id": identity or str(uuid4()), "name": name}


def test_enrollment_is_explicit_and_admin_only_with_real_active_customer(setup):
    client, admin, customer = setup
    endpoint = "/api/v1/admin/trial/participants"
    assert client.get("/api/v1/trial/status", headers=customer[2]).json() == {"active": False}
    assert client.post("/api/v1/trial/events", headers=customer[2], json=event()).status_code == 403
    assert client.post(endpoint, json={"email": customer[1]}).status_code == 401
    for role in ("customer", "staff"):
        user = actor(role)
        assert client.post(endpoint, headers=user[2], json={"email": customer[1]}).status_code == 403
        assert client.get("/api/v1/admin/trial/report", headers=user[2]).status_code == 403
        assert client.get("/api/v1/admin/trial/feedback", headers=user[2]).status_code == 403
        assert client.get(f"/api/v1/admin/trial/participants/{customer[0]}", headers=user[2]).status_code == 403
    for email in ("missing@example.test", admin[1], actor("staff")[1]):
        assert client.post(endpoint, headers=admin[2], json={"email": email}).status_code == 422
    join(client, admin, customer)
    assert client.get("/api/v1/trial/status", headers=customer[2]).json() == {"active": True}
    with SessionLocal() as db:
        assert db.query(AuditLogRow).filter_by(action="trial_enrollment_changed", target_id=customer[0]).count() == 1
    assert client.post(endpoint, headers=admin[2], json={"email": customer[1], "role": "admin"}).status_code == 422


def test_events_are_allowlisted_deduplicated_and_account_bound(setup):
    client, admin, customer = setup
    join(client, admin, customer)
    body = event("advisor_view")
    first = client.post("/api/v1/trial/events", headers=customer[2], json=body)
    assert first.json() == {"recorded": True}
    assert client.post("/api/v1/trial/events", headers=customer[2], json=body).json() == {"recorded": False}
    other = actor(); join(client, admin, other)
    assert client.post("/api/v1/trial/events", headers=other[2], json=body).json() == {"recorded": True}
    for invalid in ({**event(), "user_id": other[0]}, {**event(), "url": "secret"}, event("arbitrary"),
                    {"id": "bad", "name": "home_view"}, {**event(), "created_at": "2000-01-01"}):
        assert client.post("/api/v1/trial/events", headers=customer[2], json=invalid).status_code == 422
    detail = client.get(f"/api/v1/admin/trial/participants/{customer[0]}", headers=admin[2]).json()
    assert detail["total"] == 1 and detail["items"][0]["name"] == "advisor_view"
    assert "secret" not in str(detail)


def test_pause_blocks_new_activity_feedback_and_keeps_history(setup):
    client, admin, customer = setup
    join(client, admin, customer)
    assert client.post("/api/v1/trial/events", headers=customer[2], json=event()).status_code == 200
    with SessionLocal() as db:
        original = db.get(TrialParticipantRow, customer[0]).enrolled_at
    assert client.post("/api/v1/admin/trial/participants", headers=admin[2], json={"email": customer[1], "active": False}).status_code == 200
    assert client.get("/api/v1/trial/status", headers=customer[2]).json()["active"] is False
    assert client.post("/api/v1/trial/events", headers=customer[2], json=event()).status_code == 403
    assert client.post("/api/v1/trial/feedback", headers=customer[2], json={"id": str(uuid4()), "category": "bug", "message": "Không mở được"}).status_code == 403
    report = client.get("/api/v1/admin/trial/report", headers=admin[2]).json()
    assert report["summary"]["tracking"] == 0 and report["summary"]["used"] == 1
    join(client, admin, customer)
    with SessionLocal() as db:
        assert db.get(TrialParticipantRow, customer[0]).enrolled_at == original


def test_report_distinguishes_views_outcomes_requests_and_date_window(setup):
    client, admin, customer = setup
    join(client, admin, customer)
    other = actor(); join(client, admin, other)
    now = datetime.now(UTC)
    with SessionLocal.begin() as db:
        db.get(TrialParticipantRow, customer[0]).enrolled_at = now - timedelta(days=20)
        for name, ago in [("home_view", 0), ("home_view", 1), ("cost_view", 0), ("cost_completed", 0), ("chat_failed", 10)]:
            db.add(TrialEventRow(id=str(uuid4()), user_id=customer[0], name=name, created_at=now-timedelta(days=ago)))
        for days in (0, 10, 25):
            db.add(LeadRow(id=uuid4().hex, user_id=customer[0], vehicle_id="vinfast-amio", created_at=now-timedelta(days=days)))
    result = client.get("/api/v1/admin/trial/report?days=7", headers=admin[2])
    assert result.status_code == 200, result.text
    report = result.json()
    assert report["summary"]["enrolled"] == 2 and report["summary"]["used"] == 1
    assert report["summary"]["returned"] == 1 and report["summary"]["requests"] == 1
    assert report["summary"]["average_rating"] is None
    features = {r["name"]: r for r in report["features"]}
    assert features["home_view"] == {"name": "home_view", "events": 2, "users": 1}
    assert features["cost_completed"]["events"] == 1 and "chat_failed" not in features
    row = next(p for p in report["participants"] if p["user_id"] == other[0])
    assert row["events"] == 0 and row["last_seen"] is None
    assert client.get("/api/v1/admin/trial/report?days=30", headers=admin[2]).json()["summary"]["requests"] == 2
    for params in ("days=0", "days=91", "page=0"):
        assert client.get(f"/api/v1/admin/trial/report?{params}", headers=admin[2]).status_code == 422


def test_feedback_validation_idempotency_and_status_permissions(setup):
    client, admin, customer = setup
    join(client, admin, customer)
    body = {"id": str(uuid4()), "category": "feedback", "message": "  Dễ tìm mẫu xe phù hợp  ", "rating": 4}
    endpoint = "/api/v1/trial/feedback"
    first = client.post(endpoint, headers=customer[2], json=body)
    assert first.status_code == 201
    assert client.post(endpoint, headers=customer[2], json=body).json() == first.json()
    other = actor(); join(client, admin, other)
    assert client.post(endpoint, headers=other[2], json=body).status_code == 409
    for override in ({"message": "      "}, {"rating": 6}, {"rating": True}, {"category": "secret"}, {"user_id": other[0]}):
        assert client.post(endpoint, headers=customer[2], json={**body, **override, "id": str(uuid4())}).status_code == 422
    listing = client.get("/api/v1/admin/trial/feedback", headers=admin[2]).json()
    assert listing["total"] == 1 and listing["items"][0]["message"] == body["message"].strip()
    patch = f"/api/v1/admin/trial/feedback/{body['id']}"
    assert client.patch(patch, headers=customer[2], json={"status": "resolved"}).status_code == 403
    assert client.patch(patch, headers=admin[2], json={"status": "bad"}).status_code == 422
    assert client.patch(patch, headers=admin[2], json={"status": "resolved"}).json()["status"] == "resolved"
    summary = client.get("/api/v1/admin/trial/report", headers=admin[2]).json()["summary"]
    assert summary["feedback"] == 1 and summary["open_feedback"] == 0 and summary["average_rating"] == 4


def test_participant_pagination_has_no_silent_20_person_cap(setup):
    client, admin, _ = setup
    for _ in range(21):
        join(client, admin, actor())
    first = client.get("/api/v1/admin/trial/report?page=1", headers=admin[2]).json()
    second = client.get("/api/v1/admin/trial/report?page=2", headers=admin[2]).json()
    assert first["total"] == 21 and len(first["participants"]) == 20 and len(second["participants"]) == 1
    assert not {p["user_id"] for p in first["participants"]} & {p["user_id"] for p in second["participants"]}


def test_migration_upgrades_existing_db_without_enrolling_existing_users(monkeypatch, tmp_path):
    import app.persistence as persistence
    from sqlalchemy import create_engine, inspect, text
    url = "sqlite:///" + (tmp_path / "trial-upgrade.db").as_posix()
    engine = create_engine(url)
    persistence.Base.metadata.create_all(engine)
    with engine.begin() as connection:
        for table in ("trial_feedback", "trial_events", "trial_participants"):
            connection.execute(text("DROP TABLE " + table))
        connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) PRIMARY KEY)"))
        connection.execute(text("INSERT INTO alembic_version VALUES ('0009_account_password_change')"))
    monkeypatch.setattr(persistence, "DATABASE_URL", url)
    persistence.init_db()
    persistence.init_db()  # Restart/replay must remain safe.
    assert {"trial_participants", "trial_events", "trial_feedback"} <= set(inspect(engine).get_table_names())
    with engine.connect() as connection:
        assert connection.execute(text("SELECT COUNT(*) FROM trial_participants")).scalar_one() == 0
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0011_account_login_lockout"
    engine.dispose()
