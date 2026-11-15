"""Persist account login failures and temporary lockout across backend workers."""
import sqlalchemy as sa
from alembic import op

revision = "0011_account_login_lockout"
down_revision = "0010_trial_monitoring"
branch_labels = None
depends_on = None


def upgrade():
    existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("app_users")}
    for column in (
        sa.Column("failed_login_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_login_window_started_at", sa.Float(), nullable=True),
        sa.Column("login_locked_until", sa.Float(), nullable=True),
    ):
        if column.name not in existing:
            op.add_column("app_users", column)


def downgrade():
    for name in ("login_locked_until", "failed_login_window_started_at", "failed_login_count"):
        op.drop_column("app_users", name)
