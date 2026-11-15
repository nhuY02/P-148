"""Durable per-token idle deadlines. Existing tokens require a fresh login."""
import sqlalchemy as sa
from alembic import op

revision = "0008_access_session_idle"
down_revision = "0007_revoked_access_tokens"
branch_labels = None
depends_on = None


def upgrade():
    if "access_sessions" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table("access_sessions",
                        sa.Column("token_hash", sa.String(64), primary_key=True),
                        sa.Column("user_id", sa.String(100), nullable=False),
                        sa.Column("idle_expires_at", sa.Float(), nullable=False),
                        sa.Column("idle_timeout_seconds", sa.Integer(), nullable=False),
                        sa.Column("expires_at", sa.Float(), nullable=False))
        op.create_index("ix_access_sessions_user_id", "access_sessions", ["user_id"])
        op.create_index("ix_access_sessions_expires_at", "access_sessions", ["expires_at"])


def downgrade():
    op.drop_table("access_sessions")
