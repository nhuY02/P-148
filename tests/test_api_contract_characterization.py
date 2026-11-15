"""Characterization contract tests for auth, leads, and calculators endpoints.

These tests capture the current baseline response shapes and status codes to ensure
backend refactoring and security hardening preserve frontend API contracts.
"""

import secrets
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.persistence import SessionLocal, UserRow, init_db
from app.services.auth import hash_password

TEST_STAFF_EMAIL = f"staff-contract-{uuid4().hex}@daidaidi.vn"
TEST_STAFF_PASSWORD = secrets.token_urlsafe(32)


@pytest.fixture(autouse=True)
def ensure_db():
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


def test_contract_auth_register_and_login(client):
    # 1. Register contract
    reg_body = {
        "email": "contract_test@daidaidi.vn",
        "password": "ContractPassword123!",
        "full_name": "Nguyễn Văn Hợp Đồng",
        "role": "customer",
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_body)
    assert reg_res.status_code == 200, reg_res.text
    reg_data = reg_res.json()
    assert "id" in reg_data
    assert reg_data["email"] == "contract_test@daidaidi.vn"
    assert reg_data["role"] == "customer"
    assert reg_data["full_name"] == "Nguyễn Văn Hợp Đồng"

    # 2. Login contract
    login_body = {
        "email": "contract_test@daidaidi.vn",
        "password": "ContractPassword123!",
    }
    login_res = client.post("/api/v1/auth/login", json=login_body)
    assert login_res.status_code == 200, login_res.text
    login_data = login_res.json()
    assert "access_token" in login_data
    assert login_data["token_type"].lower() == "bearer"
    assert login_data["role"] == "customer"
    assert "expires_in" in login_data
    token = login_data["access_token"]

    # 3. Me contract
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200, me_res.text
    me_data = me_res.json()
    assert "id" in me_data
    assert me_data["email"] == "contract_test@daidaidi.vn"
    assert me_data["role"] == "customer"
    assert "full_name" in me_data


def test_contract_leads_flow(client):
    # Customer registration & login
    client.post(
        "/api/v1/auth/register",
        json={"email": "contract_leads_user@daidaidi.vn", "password": "Password123!", "full_name": "Nguyễn Văn Hợp Đồng"},
    )
    cust_res = client.post(
        "/api/v1/auth/login",
        json={"email": "contract_leads_user@daidaidi.vn", "password": "Password123!"},
    )
    cust_token = cust_res.json()["access_token"]

    # Staff login
    staff_res = client.post(
        "/api/v1/auth/staff/login",
        json={"email": TEST_STAFF_EMAIL, "password": TEST_STAFF_PASSWORD},
    )
    staff_token = staff_res.json()["access_token"]

    # 1. Create lead contract
    lead_body = {
        "kind": "purchase_advice",
        "vehicle_id": "vinfast-feliz-2025",
        "preferred_branch_id": "huy-hieu-long-bien",
        "customer_name": "Nguyễn Văn Hợp Đồng",
        "customer_phone": "0987654321",
        "amount_vnd": 0,
        "conversation_summary": "Khách cần xe đi làm 20km/ngày",
    }
    create_res = client.post(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {cust_token}"},
        json=lead_body,
    )
    assert create_res.status_code == 200, create_res.text
    lead = create_res.json()
    assert "lead_id" in lead
    assert lead["lead_id"].startswith("lead-")
    assert lead["kind"] == "purchase_advice"
    assert lead["vehicle_id"] == "vinfast-feliz-2025"
    assert lead["customer_name"] == "Nguyễn Văn Hợp Đồng"
    assert lead["customer_phone"] == "0987654321"
    assert "status" in lead
    assert "created_at" in lead
    lead_id = lead["lead_id"]

    # 2. List my leads contract
    mine_res = client.get("/api/v1/leads/mine", headers={"Authorization": f"Bearer {cust_token}"})
    assert mine_res.status_code == 200, mine_res.text
    mine_data = mine_res.json()
    assert "items" in mine_data
    assert isinstance(mine_data["items"], list)
    assert "count" in mine_data
    assert any(item.get("lead_id") == lead_id for item in mine_data["items"])

    # 3. Staff queue contract
    queue_res = client.get("/api/v1/leads", headers={"Authorization": f"Bearer {staff_token}"})
    assert queue_res.status_code == 200, queue_res.text
    queue_data = queue_res.json()
    assert "items" in queue_data
    assert isinstance(queue_data["items"], list)
    assert "count" in queue_data

    # 4. Update status contract
    status_body = {
        "status": "confirmed",
        "review_note": "Nhân viên đã gọi điện chốt lịch lái thử",
    }
    patch_res = client.patch(
        f"/api/v1/leads/{lead_id}/status",
        headers={"Authorization": f"Bearer {staff_token}"},
        json=status_body,
    )
    assert patch_res.status_code == 200, patch_res.text
    updated = patch_res.json()
    assert updated["lead_id"] == lead_id
    assert updated["status"] == "confirmed"
    assert updated["review_note"] == "Nhân viên đã gọi điện chốt lịch lái thử"


def test_contract_tools_calculators(client):
    # 1. Cost profiles contract
    profiles_res = client.get("/api/v1/tools/cost/profiles")
    assert profiles_res.status_code == 200, profiles_res.text
    assert isinstance(profiles_res.json(), (dict, list))

    # 2. Cost estimate contract
    cost_res = client.post(
        "/api/v1/tools/cost/estimate",
        json={
            "vehicle_id": "vinfast-feliz-2025",
            "daily_distance_km": 30.0,
            "charging_mode": "home",
        },
    )
    assert cost_res.status_code == 200, cost_res.text
    cost_data = cost_res.json()
    assert "monthly_electricity_cost_vnd" in cost_data or "vehicle_id" in cost_data

    # 3. Installment estimate contract
    inst_res = client.post(
        "/api/v1/tools/installment/estimate",
        json={
            "vehicle_price_vnd": 30000000,
            "down_payment_vnd": 6000000,
            "months": 12,
            "annual_interest_rate_percent": 8.0,
        },
    )
    assert inst_res.status_code == 200, inst_res.text
    inst_data = inst_res.json()
    assert "monthly_payment_vnd" in inst_data or "monthly_installment_vnd" in inst_data or "loan_amount_vnd" in inst_data

    # 4. Stores nearby contract
    nearby_res = client.post(
        "/api/v1/tools/stores/nearby",
        json={"latitude": 21.0285, "longitude": 105.8542, "limit": 3},
    )
    assert nearby_res.status_code == 200, nearby_res.text
    nearby_data = nearby_res.json()
    assert "stores" in nearby_data or isinstance(nearby_data, list)
