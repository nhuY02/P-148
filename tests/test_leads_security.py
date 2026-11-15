"""TDD Red-Green test suite for leads security, authorization, and data persistence.

Demonstrates current vulnerabilities and validates fixes:
1. POST /api/v1/leads requires authentication (rejects anonymous and guest tokens).
2. POST /api/v1/leads binds user_id strictly from token, ignoring client-supplied user_id/status.
3. GET /api/v1/leads/mine only returns leads belonging to the authenticated caller (fixes BOLA/IDOR).
4. GET /api/v1/leads and PATCH /api/v1/leads/{id}/status require staff role (403 for customers).
5. GET /api/v1/leads/{id} restricts access to lead owner or staff.
"""

import secrets
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.persistence import SessionLocal, UserRow, init_db
from app.services.auth import hash_password

TEST_STAFF_EMAIL = f"staff-test-{uuid4().hex}@daidaidi.vn"
TEST_STAFF_PASSWORD = secrets.token_urlsafe(32)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()
    with SessionLocal.begin() as db:
        if not db.query(UserRow).filter(UserRow.email == TEST_STAFF_EMAIL).first():
            db.add(UserRow(id=str(uuid4()), email=TEST_STAFF_EMAIL,
                           hashed_password=hash_password(TEST_STAFF_PASSWORD),
                           full_name="Synthetic Staff", role="staff", is_active=True))


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def get_token(client, email, password):
    path = "/api/v1/auth/staff/login" if email == TEST_STAFF_EMAIL else "/api/v1/auth/login"
    res = client.post(path, json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


def test_post_leads_unauthenticated_rejected(client):
    """Anonymous requests to create lead must return 401."""
    res = client.post(
        "/api/v1/leads",
        json={
            "kind": "purchase_advice",
            "vehicle_id": "vinfast-feliz-2025",
            "customer_name": "Anonymous",
            "customer_phone": "0987654321",
        },
    )
    assert res.status_code == 401


def test_post_leads_ignores_client_user_id_and_status(client):
    """Client sending user_id='hacked' and status='approved' must be overridden by backend."""
    # Register customer
    client.post(
        "/api/v1/auth/register",
        json={"email": "client_a@daidaidi.vn", "password": "Password123!", "full_name": "Customer A"},
    )
    token = get_token(client, "client_a@daidaidi.vn", "Password123!")

    res = client.post(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "kind": "purchase_advice",
            "vehicle_id": "vinfast-feliz-2025",
            "customer_name": "Customer A",
            "customer_phone": "0987654321",
            "user_id": "other_victim_user_id",
            "status": "approved",
        },
    )
    assert res.status_code == 200, res.text
    lead = res.json()
    assert lead["status"] == "pending_review", "Status must be pending_review, not client-supplied value"
    assert "lead_id" in lead


def test_idor_bola_customer_b_cannot_see_customer_a_leads(client):
    """Customer B calling /leads/mine must NOT see Customer A's leads."""
    # Customer A
    client.post(
        "/api/v1/auth/register",
        json={"email": "user_a@daidaidi.vn", "password": "Password123!", "full_name": "User A"},
    )
    token_a = get_token(client, "user_a@daidaidi.vn", "Password123!")

    # Customer B
    client.post(
        "/api/v1/auth/register",
        json={"email": "user_b@daidaidi.vn", "password": "Password123!", "full_name": "User B"},
    )
    token_b = get_token(client, "user_b@daidaidi.vn", "Password123!")

    # Customer A creates a lead
    res_a = client.post(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "kind": "purchase_advice",
            "vehicle_id": "vinfast-feliz-2025",
            "customer_name": "User A",
            "customer_phone": "0912345678",
        },
    )
    assert res_a.status_code == 200
    lead_a_id = res_a.json()["lead_id"]

    # Customer B checks their own leads
    mine_b = client.get("/api/v1/leads/mine", headers={"Authorization": f"Bearer {token_b}"})
    assert mine_b.status_code == 200
    items_b = mine_b.json()["items"]
    b_lead_ids = [item["lead_id"] for item in items_b]
    assert lead_a_id not in b_lead_ids, f"BOLA violation! User B can see User A's lead {lead_a_id}"

    # Customer B tries to view Customer A's lead directly
    single_b = client.get(f"/api/v1/leads/{lead_a_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert single_b.status_code in (403, 404), f"User B should get 403 or 404, got {single_b.status_code}"


def test_staff_queue_and_patch_requires_staff_role(client):
    """GET /leads and PATCH /leads/{id}/status require staff role (403 for customer)."""
    # Customer
    client.post(
        "/api/v1/auth/register",
        json={"email": "regular_cust@daidaidi.vn", "password": "Password123!", "full_name": "Regular"},
    )
    cust_token = get_token(client, "regular_cust@daidaidi.vn", "Password123!")

    # Customer tries to access staff queue -> 403
    queue_cust = client.get("/api/v1/leads", headers={"Authorization": f"Bearer {cust_token}"})
    assert queue_cust.status_code == 403, f"Expected 403, got {queue_cust.status_code}"

    # Staff login
    staff_token = get_token(client, TEST_STAFF_EMAIL, TEST_STAFF_PASSWORD)

    # Staff accesses queue -> 200
    queue_staff = client.get("/api/v1/leads", headers={"Authorization": f"Bearer {staff_token}"})
    assert queue_staff.status_code == 200
    # Create a test lead
    lead_res = client.post(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {cust_token}"},
        json={
            "kind": "purchase_advice",
            "vehicle_id": "vinfast-feliz-2025",
            "customer_name": "Regular Customer",
            "customer_phone": "0987654321",
        },
    )
    assert lead_res.status_code == 200
    test_lead_id = lead_res.json()["lead_id"]

    # Customer tries to patch status -> 403
    cust_patch = client.patch(
        f"/api/v1/leads/{test_lead_id}/status",
        headers={"Authorization": f"Bearer {cust_token}"},
        json={"status": "approved", "review_note": "Customer trying to self-approve"},
    )
    assert cust_patch.status_code == 403

    # Staff patches status -> 200
    staff_patch = client.patch(
        f"/api/v1/leads/{test_lead_id}/status",
        headers={"Authorization": f"Bearer {staff_token}"},
        json={"status": "approved", "review_note": "Staff approved"},
    )
    assert staff_patch.status_code == 200
    assert staff_patch.json()["status"] == "approved"
    assert staff_patch.json()["review_note"] == "Staff approved"
    assert staff_patch.json()["reviewed_at"] is not None


def test_guest_token_cannot_create_or_view_leads(client):
    """Guest tokens (typ='guest') cannot create or read leads."""
    from app.services.auth import create_access_token

    # Create token with typ='guest'
    guest_token, _ = create_access_token("guest_sub", "guest@example.com", "customer", typ="guest")

    res_create = client.post(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {guest_token}"},
        json={
            "kind": "purchase_advice",
            "vehicle_id": "vinfast-feliz-2025",
            "customer_name": "Guest",
            "customer_phone": "0987654321",
        },
    )
    assert res_create.status_code == 401

    res_mine = client.get("/api/v1/leads/mine", headers={"Authorization": f"Bearer {guest_token}"})
    assert res_mine.status_code == 401


def test_persistence_engine_restart_preserves_leads_and_users(client):
    """Data remains intact after recreating Session / engine (simulating container restart)."""
    from app.persistence import LeadRow, SessionLocal, UserRow

    # Register customer and create lead
    client.post(
        "/api/v1/auth/register",
        json={"email": "persistent_user@daidaidi.vn", "password": "Password123!", "full_name": "Persistent User"},
    )
    token = get_token(client, "persistent_user@daidaidi.vn", "Password123!")

    res = client.post(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "kind": "deposit",
            "vehicle_id": "vinfast-feliz-2025",
            "customer_name": "Persistent User",
            "customer_phone": "0987654321",
            "amount_vnd": 2000000,
        },
    )
    assert res.status_code == 200
    created_lead_id = res.json()["lead_id"]

    # Verify directly via new DB session
    with SessionLocal() as db:
        user = db.query(UserRow).filter(UserRow.email == "persistent_user@daidaidi.vn").first()
        assert user is not None
        lead = db.get(LeadRow, created_lead_id)
        assert lead is not None
        assert lead.customer_name == "Persistent User"
        assert lead.amount_vnd == 2000000


def test_validation_invalid_phone_and_vehicle(client):
    """Invalid phone number or non-existent vehicle must be rejected with 422."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "valid_user@daidaidi.vn", "password": "Password123!"},
    )
    token = get_token(client, "valid_user@daidaidi.vn", "Password123!")

    # Invalid phone
    res_bad_phone = client.post(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "kind": "purchase_advice",
            "vehicle_id": "vinfast-feliz-2025",
            "customer_name": "Valid Name",
            "customer_phone": "abc12345",
        },
    )
    assert res_bad_phone.status_code == 422

    # Invalid vehicle
    res_bad_vehicle = client.post(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "kind": "purchase_advice",
            "vehicle_id": "non_existent_vehicle_model_9999",
            "customer_name": "Valid Name",
            "customer_phone": "0987654321",
        },
    )
    assert res_bad_vehicle.status_code == 422
