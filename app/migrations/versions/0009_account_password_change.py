"""Require a personal password for newly provisioned internal accounts."""
import sqlalchemy as sa
from alembic import op

revision = "0009_account_password_change"
down_revision = "0008_access_session_idle"
branch_labels = None
depends_on = None


def upgrade():
    if "must_change_password" not in {c["name"] for c in sa.inspect(op.get_bind()).get_columns("app_users")}:
        op.add_column("app_users", sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    op.drop_column("app_users", "must_change_password")
