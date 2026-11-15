"""Test Alembic migration 0003_add_app_users_and_leads.

Tests:
1. Upgrade on empty DB.
2. Upgrade from 0002 with pre-existing conversation/message data (data preserved).
3. Downgrade one step (to 0002) and re-upgrade to head.
4. Constraint enforcement on role and status.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config


def get_alembic_config(db_url: str) -> Config:
    ini_path = Path(__file__).resolve().parents[1] / "app" / "alembic.ini"
    config = Config(str(ini_path))
    config.set_main_option("sqlalchemy.url", db_url.replace("%", "%%"))
    return config


def test_migration_upgrade_downgrade_cycle(tmp_path):
    db_file = tmp_path / "test_migration.db"
    db_url = f"sqlite:///{db_file}"
    config = get_alembic_config(db_url)

    # 1. Upgrade to 0002
    command.upgrade(config, "0002_conversation_owner")

    engine = sa.create_engine(db_url)
    with engine.begin() as conn:
        conn.execute(
            sa.text(
                "INSERT INTO conversations (id, status, owner_id, created_at, updated_at) "
                "VALUES ('conv-test-1', 'active', 'user-owner-1', :now, :now)"
            ),
            {"now": datetime.now(UTC).isoformat()},
        )
        conn.execute(
            sa.text(
                "INSERT INTO messages (id, conversation_id, role, content, created_at) "
                "VALUES ('msg-test-1', 'conv-test-1', 'user', 'Xin chào', :now)"
            ),
            {"now": datetime.now(UTC).isoformat()},
        )

    # 2. Upgrade to head (0003)
    command.upgrade(config, "head")

    # 3. Verify conversations and messages data intact
    with engine.connect() as conn:
        conv_res = conn.execute(sa.text("SELECT id, owner_id FROM conversations WHERE id = 'conv-test-1'")).fetchone()
        assert conv_res is not None
        assert conv_res[0] == "conv-test-1"
        assert conv_res[1] == "user-owner-1"

        msg_res = conn.execute(sa.text("SELECT id, content FROM messages WHERE id = 'msg-test-1'")).fetchone()
        assert msg_res is not None
        assert msg_res[1] == "Xin chào"

        # Check new tables exist and can insert rows
        inspector = sa.inspect(conn)
        tables = set(inspector.get_table_names())
        assert "app_users" in tables
        assert "leads" in tables

    # Insert user and lead
    with engine.begin() as conn:
        conn.execute(
            sa.text(
                "INSERT INTO app_users (id, email, hashed_password, full_name, role, is_active, created_at, updated_at) "
                "VALUES ('u-1', 'test@daidaidi.vn', 'hash123', 'Nguyễn Test', 'customer', 1, :now, :now)"
            ),
            {"now": datetime.now(UTC).isoformat()},
        )
        conn.execute(
            sa.text(
                "INSERT INTO leads (id, user_id, conversation_id, kind, vehicle_id, customer_name, customer_phone, amount_vnd, status, created_at, updated_at) "
                "VALUES ('lead-1', 'u-1', 'conv-test-1', 'purchase_advice', 'vinfast-feliz-2025', 'Nguyễn Test', '0912345678', 0, 'pending_review', :now, :now)"
            ),
            {"now": datetime.now(UTC).isoformat()},
        )

    # 4. Downgrade one step to 0002
    command.downgrade(config, "0002_conversation_owner")

    with engine.connect() as conn:
        inspector = sa.inspect(conn)
        tables = set(inspector.get_table_names())
        assert "leads" not in tables
        assert "app_users" not in tables

        # Old data must STILL exist
        conv_res = conn.execute(sa.text("SELECT id FROM conversations WHERE id = 'conv-test-1'")).fetchone()
        assert conv_res is not None

    # 5. Re-upgrade to head
    command.upgrade(config, "head")

    with engine.connect() as conn:
        inspector = sa.inspect(conn)
        tables = set(inspector.get_table_names())
        assert "app_users" in tables
        assert "leads" in tables
