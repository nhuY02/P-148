"""End-to-end API tests for consultation through sales handoff."""

import secrets
from uuid import uuid4

import pytest

from app.persistence import SessionLocal, UserRow, init_db
from app.services.auth import hash_password

TEST_STAFF_EMAIL = f"staff-flow-{uuid4().hex}@daidaidi.vn"
TEST_STAFF_PASSWORD = secrets.token_urlsafe(32)
TEST_CUSTOMER_EMAIL = f"customer-flow-{uuid4().hex}@gmail.com"
TEST_CUSTOMER_PASSWORD = secrets.token_urlsafe(32)


@pytest.fixture(autouse=True)
def setup_full_flow_db() -> None:
    init_db()
    with SessionLocal.begin() as db:
        for email, password, role, name in (
            (TEST_STAFF_EMAIL, TEST_STAFF_PASSWORD, "staff", "Synthetic Staff"),
            (TEST_CUSTOMER_EMAIL, TEST_CUSTOMER_PASSWORD, "customer", "Synthetic Customer"),
        ):
            if not db.query(UserRow).filter(UserRow.email == email).first():
                db.add(UserRow(id=str(uuid4()), email=email, hashed_password=hash_password(password),
                               full_name=name, role=role, is_active=True))


async def _login(client, email: str, password: str) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.mark.asyncio
async def test_customer_to_staff_handoff_is_permission_checked_and_reviewed(client) -> None:
    customer = await _login(client, TEST_CUSTOMER_EMAIL, TEST_CUSTOMER_PASSWORD)
    staff = await _login(client, TEST_STAFF_EMAIL, TEST_STAFF_PASSWORD)

    created = await client.post(
        "/api/v1/leads",
        headers=customer,
        json={
            "kind": "purchase_advice",
            "vehicle_id": "vinfast-kyo",
            "customer_name": "Khách thử E2E",
            "customer_phone": "0900000000",
            "amount_vnd": 0,
            "conversation_summary": "Synthetic API acceptance record.",
        },
    )
    assert created.status_code == 201
    lead_id = created.json()["lead_id"]
    assert created.json()["status"] == "pending_review"

    forbidden = await client.get("/api/v1/leads", headers=customer)
    assert forbidden.status_code == 403

    queue = await client.get("/api/v1/leads", headers=staff)
    assert queue.status_code == 200
    assert lead_id in {item["lead_id"] for item in queue.json()["items"]}

    reviewed = await client.patch(
        f"/api/v1/leads/{lead_id}/status",
        headers=staff,
        json={"status": "approved", "review_note": "Synthetic human review."},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == "approved"

    mine = await client.get("/api/v1/leads/mine", headers=customer)
    assert mine.status_code == 200
    assert any(item["lead_id"] == lead_id and item["status"] == "approved" for item in mine.json()["items"])


@pytest.mark.asyncio
async def test_authenticated_conversation_cannot_be_read_by_another_customer(client) -> None:
    owner = await _login(client, TEST_CUSTOMER_EMAIL, TEST_CUSTOMER_PASSWORD)
    other_email = f"round5-{uuid4()}@example.test"
    registered = await client.post(
        "/api/v1/auth/register",
        json={
            "email": other_email,
            "password": "Synthetic@123456",
            "full_name": "Khách synthetic khác",
            "role": "customer",
        },
    )
    assert registered.status_code == 201
    other = await _login(client, other_email, "Synthetic@123456")

    first = await client.post(
        "/api/v1/chat",
        headers=owner,
        json={"message": "Kyo một pin đi được bao xa?"},
    )
    assert first.status_code == 200

    denied = await client.post(
        "/api/v1/chat",
        headers=other,
        json={
            "message": "Còn hai pin?",
            "conversation_id": first.json()["conversation_id"],
        },
    )
    assert denied.status_code == 404
    assert denied.json()["detail"] == "Không tìm thấy hội thoại."


@pytest.mark.asyncio
async def test_guest_conversation_rejects_wrong_session_token(client) -> None:
    first = await client.post(
        "/api/v1/chat",
        json={"message": "Kyo một pin đi được bao xa?"},
    )
    assert first.status_code == 200

    denied = await client.post(
        "/api/v1/chat",
        json={
            "message": "Còn hai pin?",
            "conversation_id": first.json()["conversation_id"],
            "session_token": "wrong-synthetic-session-token",
        },
    )
    assert denied.status_code == 404
    assert denied.json()["detail"] == "Không tìm thấy hội thoại."
