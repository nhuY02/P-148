"""Add notifications table for real-time user notifications.

Revision ID: 0004_add_notifications
Revises: 0003_add_app_users_and_leads
"""

import sqlalchemy as sa
from alembic import op

revision = "0004_add_notifications"
down_revision = "0003_add_app_users_and_leads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "notifications" not in tables:
        op.create_table(
            "notifications",
            sa.Column("id", sa.String(length=100), primary_key=True, nullable=False),
            sa.Column("user_id", sa.String(length=100), sa.ForeignKey("app_users.id"), nullable=False),
            sa.Column("lead_id", sa.String(length=100), sa.ForeignKey("leads.id"), nullable=True),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("kind", sa.String(length=50), server_default="lead_status", nullable=False),
            sa.Column("link", sa.String(length=255), nullable=True),
            sa.Column("is_read", sa.Boolean(), server_default=sa.false(), nullable=False),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        )
        op.create_index("ix_notifications_user_id", "notifications", ["user_id"], unique=False)
        op.create_index(
            "ix_notifications_user_id_created_at",
            "notifications",
            ["user_id", "created_at"],
            unique=False,
        )
        op.create_index(
            "ix_notifications_user_id_is_read",
            "notifications",
            ["user_id", "is_read"],
            unique=False,
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "notifications" in tables:
        indexes = {idx["name"] for idx in inspector.get_indexes("notifications")}
        if "ix_notifications_user_id_is_read" in indexes:
            op.drop_index("ix_notifications_user_id_is_read", table_name="notifications")
        if "ix_notifications_user_id_created_at" in indexes:
            op.drop_index("ix_notifications_user_id_created_at", table_name="notifications")
        if "ix_notifications_user_id" in indexes:
            op.drop_index("ix_notifications_user_id", table_name="notifications")
        op.drop_table("notifications")
