"""Turnstile verification for risk-triggered login; no success caching or bypass."""
import hashlib
import hmac
import logging
from datetime import datetime

import httpx
from fastapi import HTTPException

from app.config import get_settings

logger = logging.getLogger(__name__)
SITEVERIFY = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


def _unavailable():
    return HTTPException(503, "Bước xác minh tạm thời chưa sẵn sàng. Chị thử lại sau nhé.")


def _configuration():
    cfg = get_settings()
    hosts = {host.strip().lower().rstrip(".") for host in cfg.turnstile_allowed_hostnames if host.strip()}
    test_key = any(key.startswith(("1x000000", "2x000000", "3x000000"))
                   for key in (cfg.turnstile_site_key, cfg.turnstile_secret_key))
    if (not cfg.turnstile_site_key or not cfg.turnstile_secret_key or not cfg.jwt_secret_key or not hosts
            or (cfg.app_env == "production" and test_key)):
        raise _unavailable()
    return cfg, hosts


def _binding(email, role, cfg):
    # Opaque account/portal binding; no plaintext email goes to Cloudflare.
    return hmac.new(cfg.jwt_secret_key.encode(), f"login:{role}:{email.strip().lower()}".encode(), hashlib.sha256).hexdigest()


def _challenge(email, role, cfg):
    return HTTPException(403, detail={"code": "captcha_required",
        "message": "Chị hoàn tất bước xác minh bên dưới rồi bấm Đăng nhập lại nhé.",
        "captcha": {"site_key": cfg.turnstile_site_key, "action": "login", "cdata": _binding(email, role, cfg)}},
        headers={"X-Auth-Error": "captcha_required"})


def _siteverify(secret, token):
    with httpx.Client(timeout=httpx.Timeout(5, connect=2), follow_redirects=False) as client:
        response = client.post(SITEVERIFY, data={"secret": secret, "response": token})
        response.raise_for_status()
        return response.json()


def verify_login_captcha(token, email, role, now):
    cfg, hosts = _configuration()
    if not token:
        raise _challenge(email, role, cfg)
    try:
        proof = _siteverify(cfg.turnstile_secret_key, token)
    except (httpx.HTTPError, ValueError):
        logger.warning("login_captcha_verification_unavailable")
        raise _unavailable() from None
    if isinstance(proof, dict) and isinstance(proof.get("error-codes"), list) and any(
            code in {"missing-input-secret", "invalid-input-secret", "internal-error"}
            for code in proof["error-codes"] if isinstance(code, str)):
        logger.warning("login_captcha_provider_unavailable")
        raise _unavailable()
    valid = isinstance(proof, dict) and proof.get("success") is True
    if valid:
        try:
            issued = datetime.fromisoformat(proof.get("challenge_ts", "").replace("Z", "+00:00"))
            valid = (issued.tzinfo is not None and -60 <= now - issued.timestamp() <= 300
                     and isinstance(proof.get("hostname"), str) and proof["hostname"].lower().rstrip(".") in hosts
                     and proof.get("action") == "login" and isinstance(proof.get("cdata"), str)
                     and hmac.compare_digest(proof["cdata"], _binding(email, role, cfg)))
        except (ValueError, TypeError, AttributeError, OverflowError):
            valid = False
    if not valid:
        raise _challenge(email, role, cfg)
