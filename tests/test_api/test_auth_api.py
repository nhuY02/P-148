"""Integration tests for Authentication API."""

import pytest
import secrets
from uuid import uuid4

from app.persistence import SessionLocal, UserRow, init_db
from app.services.auth import hash_password

TEST_STAFF_EMAIL = f"staff-api-{uuid4().hex}@daidaidi.vn"
TEST_STAFF_PASSWORD = secrets.token_urlsafe(32)
TEST_CUSTOMER_EMAIL = f"customer-api-{uuid4().hex}@gmail.com"
TEST_CUSTOMER_PASSWORD = secrets.token_urlsafe(32)


@pytest.fixture(autouse=True)
def setup_test_db():
    init_db()
    with SessionLocal.begin() as db:
        for email, password, role, name in (
            (TEST_STAFF_EMAIL, TEST_STAFF_PASSWORD, "staff", "Synthetic Staff"),
            (TEST_CUSTOMER_EMAIL, TEST_CUSTOMER_PASSWORD, "customer", "Synthetic Customer"),
        ):
            if not db.query(UserRow).filter(UserRow.email == email).first():
                db.add(UserRow(id=str(uuid4()), email=email, hashed_password=hash_password(password),
                               full_name=name, role=role, is_active=True))


@pytest.mark.asyncio
async def test_staff_login_success(client):
    response = await client.post(
        "/api/v1/auth/staff/login",
        json={"email": TEST_STAFF_EMAIL, "password": TEST_STAFF_PASSWORD},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["role"] == "staff"


@pytest.mark.asyncio
async def test_customer_login_success(client):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": TEST_CUSTOMER_EMAIL, "password": TEST_CUSTOMER_PASSWORD},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["role"] == "customer"


@pytest.mark.asyncio
async def test_login_invalid_password(client):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": TEST_STAFF_EMAIL, "password": "WrongPassword"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_me(client):
    login_resp = await client.post(
        "/api/v1/auth/staff/login",
        json={"email": TEST_STAFF_EMAIL, "password": TEST_STAFF_PASSWORD},
    )
    token = login_resp.json()["access_token"]

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    user_data = response.json()
    assert user_data["email"] == TEST_STAFF_EMAIL
    assert user_data["role"] == "staff"
