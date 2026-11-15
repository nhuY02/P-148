"""Conditional CAPTCHA is enforced on the server before password verification."""
from datetime import UTC, datetime

import httpx
import pytest
from fastapi import HTTPException

from app.api import auth_routes
from app.config import get_settings
from app.persistence import SessionLocal, UserRow
from app.services import login_captcha
from tests.test_account_login_lockout import setup, login, PASSWORD, PATHS


@pytest.fixture
def captcha_config(monkeypatch):
    cfg = get_settings()
    for field, value in {"login_captcha_enabled": True, "turnstile_site_key": "production-public-test-fixture",
                         "turnstile_secret_key": "private-test-fixture", "turnstile_allowed_hostnames": ["shop.example.test"],
                         "app_env": "production"}.items():
        monkeypatch.setattr(cfg, field, value)
    return cfg


def proof(email, role, now, cfg, **changes):
    return {"success": True, "hostname": "shop.example.test", "action": "login",
            "cdata": login_captcha._binding(email, role, cfg),
            "challenge_ts": datetime.fromtimestamp(now, UTC).isoformat(), **changes}


@pytest.mark.parametrize("role", ["customer", "staff", "admin"])
def test_after_three_failures_correct_password_also_needs_captcha(setup, captcha_config, monkeypatch, role):
    client, users, clock = setup
    uid, email = users[role]
    for _ in range(3):
        assert login(client, email, portal=role).status_code == 401
    blocked = login(client, email, PASSWORD, role)
    assert blocked.status_code == 403 and blocked.json()["detail"]["code"] == "captcha_required"
    assert blocked.headers["X-Auth-Error"] == "captcha_required"
    assert "private-test-fixture" not in blocked.text and email not in str(blocked.json()["detail"]["captcha"])
    with SessionLocal() as db:
        assert db.get(UserRow, uid).failed_login_count == 3
    monkeypatch.setattr(login_captcha, "_siteverify", lambda secret, token: proof(email, role, clock[0], captcha_config))
    response = client.post(PATHS[role],
        json={"email": email, "password": PASSWORD, "captcha_token": "synthetic-proof"})
    assert response.status_code == 200
    with SessionLocal() as db:
        assert db.get(UserRow, uid).failed_login_count == 0


def test_captcha_does_not_bypass_fifth_failure_or_an_existing_lock(setup, captcha_config, monkeypatch):
    client, users, clock = setup
    uid, email = users["customer"]
    for _ in range(3):
        login(client, email)
    calls = []
    def verified(secret, token):
        calls.append(token)
        return proof(email, "customer", clock[0], captcha_config)
    monkeypatch.setattr(login_captcha, "_siteverify", verified)
    for expected in (401, 429):
        result = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong", "captcha_token": "proof"})
        assert result.status_code == expected
    assert login(client, email, PASSWORD).status_code == 429
    assert len(calls) == 2


@pytest.mark.parametrize("changes", [
    {"success": False, "error-codes": ["timeout-or-duplicate"]}, {"success": "true"},
    {"hostname": "attacker.example"}, {"action": "register"}, {"cdata": "0" * 64},
    {"challenge_ts": "invalid"}, {"challenge_ts": "1970-01-01T00:00:00Z"},
    {"challenge_ts": "2099-01-01T00:00:00Z"}, {"challenge_ts": None},
])
def test_forged_expired_and_mismatched_tokens_are_rejected(captcha_config, monkeypatch, changes):
    now = 100_000
    monkeypatch.setattr(login_captcha, "_siteverify", lambda secret, token: proof("buyer@example.test", "customer", now, captcha_config, **changes))
    with pytest.raises(HTTPException) as exc:
        login_captcha.verify_login_captcha("proof", "buyer@example.test", "customer", now)
    assert exc.value.status_code == 403


def test_each_login_verifies_again_instead_of_reusing_success(captcha_config, monkeypatch):
    responses = iter([proof("buyer@example.test", "customer", 100_000, captcha_config),
                      {"success": False, "error-codes": ["timeout-or-duplicate"]}])
    monkeypatch.setattr(login_captcha, "_siteverify", lambda secret, token: next(responses))
    login_captcha.verify_login_captcha("same-proof", "buyer@example.test", "customer", 100_000)
    with pytest.raises(HTTPException):
        login_captcha.verify_login_captcha("same-proof", "buyer@example.test", "customer", 100_000)


@pytest.mark.parametrize("email,role", [("other@example.test", "customer"), ("buyer@example.test", "admin")])
def test_binding_prevents_proof_from_another_account_or_portal(captcha_config, monkeypatch, email, role):
    monkeypatch.setattr(login_captcha, "_siteverify", lambda secret, token: proof("buyer@example.test", "customer", 100_000, captcha_config))
    with pytest.raises(HTTPException) as exc:
        login_captcha.verify_login_captcha("proof", email, role, 100_000)
    assert exc.value.status_code == 403


def test_provider_unavailable_fails_closed_without_logging_proof_or_secret(captcha_config, monkeypatch, caplog):
    def fail(*args):
        raise httpx.ConnectError("private-token-and-secret")
    monkeypatch.setattr(login_captcha, "_siteverify", fail)
    with pytest.raises(HTTPException) as exc:
        login_captcha.verify_login_captcha("private-proof", "buyer@example.test", "customer", 100_000)
    assert exc.value.status_code == 503 and "private" not in caplog.text


@pytest.mark.parametrize("code", ["invalid-input-secret", "internal-error"])
def test_provider_service_errors_do_not_ask_the_customer_to_solve_forever(captcha_config, monkeypatch, code):
    monkeypatch.setattr(login_captcha, "_siteverify", lambda secret, token: {"success": False, "error-codes": [code]})
    with pytest.raises(HTTPException) as exc:
        login_captcha.verify_login_captcha("proof", "buyer@example.test", "customer", 100_000)
    assert exc.value.status_code == 503


@pytest.mark.parametrize("field,value", [("turnstile_secret_key", ""), ("turnstile_site_key", ""),
    ("turnstile_allowed_hostnames", []), ("turnstile_site_key", "1x00000000000000000000AA")])
def test_missing_configuration_and_production_test_keys_never_accept(captcha_config, monkeypatch, field, value):
    monkeypatch.setattr(captcha_config, field, value)
    with pytest.raises(HTTPException) as exc:
        login_captcha.verify_login_captcha("proof", "buyer@example.test", "customer", 100_000)
    assert exc.value.status_code == 503


def test_ip_request_pressure_challenges_unknown_accounts_too(setup, captcha_config):
    from fastapi.testclient import TestClient
    from app.main import app
    key = "login:198.51.100.81"
    auth_routes._REQUEST_TIMESTAMPS.pop(key, None)
    try:
        with TestClient(app, client=("198.51.100.81", 1234)) as client:
            for i in range(3):
                assert login(client, f"missing-{i}@example.test").status_code == 401
            assert login(client, "another-missing@example.test").status_code == 403
    finally:
        auth_routes._REQUEST_TIMESTAMPS.pop(key, None)


def test_ordinary_first_login_does_not_contact_captcha_provider(setup, captcha_config, monkeypatch):
    client, users, _ = setup
    def unexpected(*args):
        raise AssertionError("ordinary login must not contact the CAPTCHA provider")
    monkeypatch.setattr(login_captcha, "_siteverify", unexpected)
    assert login(client, users["customer"][1], PASSWORD).status_code == 200


def test_siteverify_uses_fixed_https_endpoint_and_does_not_send_password_or_email(monkeypatch):
    original = httpx.Client
    captured = []
    def respond(request):
        captured.append(request)
        return httpx.Response(200, json={"success": False})
    monkeypatch.setattr(login_captcha.httpx, "Client", lambda **kwargs: original(transport=httpx.MockTransport(respond), **kwargs))
    assert login_captcha._siteverify("private-fixture", "proof-fixture") == {"success": False}
    assert str(captured[0].url) == login_captcha.SITEVERIFY
    assert captured[0].content == b"secret=private-fixture&response=proof-fixture"
