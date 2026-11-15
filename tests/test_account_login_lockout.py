"""Account lockout persists independently of IP and login portal."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import auth_routes
from app.main import app
from app.persistence import AccessSessionRow, SessionLocal, UserRow, init_db
from app.services.auth import hash_password

PASSWORD = "LockoutPassword123!"
PATHS = {"customer": "/api/v1/auth/login", "staff": "/api/v1/auth/staff/login", "admin": "/api/v1/auth/admin/login"}


@pytest.fixture
def setup(monkeypatch):
    init_db()
    # A controllable clock avoids waiting or changing the system clock.
    clock = [100_000.0]
    monkeypatch.setattr(auth_routes, "time", type("Clock", (), {"time": staticmethod(lambda: clock[0])}))
    hashed = hash_password(PASSWORD)
    users = {role: (uuid4().hex, f"lock-{uuid4().hex}@example.test") for role in PATHS}
    with SessionLocal.begin() as db:
        for role, (uid, email) in users.items():
            db.add(UserRow(id=uid, email=email, role=role, hashed_password=hashed))
    with TestClient(app) as client:
        yield client, users, clock


def login(client, email, password="wrong", portal="customer"):
    return client.post(PATHS[portal], json={"email": email, "password": password})


@pytest.mark.parametrize("role", PATHS)
def test_fifth_failure_locks_even_correct_password_then_expiry_allows_login(setup, role):
    client, users, clock = setup
    uid, email = users[role]
    for _ in range(4):
        assert login(client, email, portal=role).status_code == 401
    fifth = login(client, email, portal=role)
    assert fifth.status_code == 429
    assert fifth.headers["Retry-After"] == "600"
    assert fifth.headers["X-Auth-Error"] == "account_locked"
    assert "tạm khóa" in fifth.json()["detail"]
    clock[0] += 61
    locked = login(client, email, PASSWORD, role)
    assert locked.status_code == 429
    assert locked.headers["Retry-After"] == "539"
    with SessionLocal() as db:
        assert db.query(AccessSessionRow).filter_by(user_id=uid).count() == 0
    clock[0] += 539
    assert login(client, email, PASSWORD, role).status_code == 200
    with SessionLocal() as db:
        user = db.get(UserRow, uid)
        assert user.failed_login_count == 0
        assert user.login_locked_until is None


def test_failures_shared_across_portals_ips_and_new_clients(setup):
    client, users, clock = setup
    uid, email = users["customer"]
    for portal in ("customer", "staff", "admin", "customer"):
        assert login(client, email, portal=portal).status_code == 401
    with TestClient(app, client=("198.51.100.70", 1234)) as other:
        assert login(other, email, portal="staff").status_code == 429
    # A newly constructed client must read the database lock, rather than process-local state.
    with TestClient(app, client=("198.51.100.71", 1234)) as other:
        assert login(other, email, PASSWORD).status_code == 429
        assert login(other, users["staff"][1], PASSWORD, "staff").status_code == 200
    with SessionLocal() as db:
        assert db.get(UserRow, uid).failed_login_count == 5


def test_success_resets_failure_count_but_wrong_portal_does_not(setup):
    client, users, clock = setup
    uid, email = users["customer"]
    for _ in range(4):
        assert login(client, email).status_code == 401
    assert login(client, email, PASSWORD, "staff").status_code == 403
    with SessionLocal() as db:
        assert db.get(UserRow, uid).failed_login_count == 4
    assert login(client, email, PASSWORD).status_code == 200
    assert login(client, email).status_code == 401
    with SessionLocal() as db:
        assert db.get(UserRow, uid).failed_login_count == 1


def test_old_failures_expire_and_expired_lock_can_start_a_new_window(setup):
    client, users, clock = setup
    uid, email = users["customer"]
    for _ in range(4):
        assert login(client, email).status_code == 401
    clock[0] += 900
    assert login(client, email).status_code == 401
    with SessionLocal() as db:
        assert db.get(UserRow, uid).failed_login_count == 1
    for _ in range(3):
        assert login(client, email).status_code == 401
    assert login(client, email).status_code == 429
    clock[0] += 600
    assert login(client, email).status_code == 401
    with SessionLocal() as db:
        assert db.get(UserRow, uid).failed_login_count == 1
        assert db.get(UserRow, uid).login_locked_until is None


def test_ip_rate_limit_still_applies(setup):
    client, users, clock = setup
    key = "login:198.51.100.72"
    auth_routes._REQUEST_TIMESTAMPS.pop(key, None)
    try:
        with TestClient(app, client=("198.51.100.72", 1234)) as other:
            for _ in range(15):
                assert login(other, "missing@example.test").status_code == 401
            blocked = login(other, users["customer"][1], PASSWORD)
            assert blocked.status_code == 429
            assert "Quá nhiều yêu cầu" in blocked.json()["detail"]
    finally:
        auth_routes._REQUEST_TIMESTAMPS.pop(key, None)


def test_lockout_migration_preserves_existing_accounts(monkeypatch):
    from importlib import import_module
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    migration = import_module("app.migrations.versions.0011_account_login_lockout")
    isolated_engine = sa.create_engine("sqlite://")
    with isolated_engine.begin() as connection:
        connection.execute(sa.text("CREATE TABLE app_users (id TEXT PRIMARY KEY, email TEXT)"))
        connection.execute(sa.text("INSERT INTO app_users VALUES ('existing', 'existing@example.test')"))
        monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(connection)))
        migration.upgrade()
        migration.upgrade()  # Also safe for schemas created by the baseline metadata.
        row = connection.execute(sa.text("SELECT * FROM app_users")).mappings().one()
        assert row["email"] == "existing@example.test"
        assert row["failed_login_count"] == 0
        assert row["login_locked_until"] is None
        migration.downgrade()
        assert {c["name"] for c in sa.inspect(connection).get_columns("app_users")} == {"id", "email"}
    isolated_engine.dispose()
