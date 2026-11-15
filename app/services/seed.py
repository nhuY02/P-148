"""Create explicitly configured bootstrap accounts without shipping default credentials."""

import logging
import os
from uuid import uuid4

from app.config import get_settings
from app.persistence import SessionLocal, UserRow
from app.services.auth import hash_password

logger = logging.getLogger(__name__)


def seed_configured_accounts() -> None:
    """Create explicitly configured bootstrap users without modifying existing accounts."""
    settings = get_settings()

    def create_bootstrap_account(email_key: str, password_key: str, role: str, name: str) -> None:
        email = (os.getenv(email_key) or "").strip().lower()
        password = os.getenv(password_key) or ""
        if not email and not password:
            return
        if not email or not password:
            logger.warning("Skipping %s bootstrap account: configure both %s and %s", role, email_key, password_key)
            return
        existing = db.query(UserRow).filter(UserRow.email == email).first()
        if existing:
            # The database is authoritative. Bootstrap settings must never
            # reset a password or silently change a user's existing role.
            return
        db.add(UserRow(id=str(uuid4()), email=email, hashed_password=hash_password(password),
                       full_name=name, role=role, is_active=True))
        logger.info("Created configured %s bootstrap account", role)

    with SessionLocal() as db:
        create_bootstrap_account("ADMIN_EMAIL", "ADMIN_PASSWORD", "admin", "Quản trị hệ thống")
        create_bootstrap_account("STAFF_EMAIL", "STAFF_PASSWORD", "staff", "Nhân viên")

        # Demo accounts require explicit credentials and remain disabled by default.
        demo_seed = os.getenv("DEMO_SEED", "false").strip().lower() in ("true", "1", "yes")
        if demo_seed and settings.app_env != "production":
            create_bootstrap_account("CUSTOMER_EMAIL", "CUSTOMER_PASSWORD", "customer", "Khách hàng mẫu")

        db.commit()
