"""Durable account/global time-window model quota and expiring reservations."""
import sqlalchemy as sa
from alembic import op

revision = "0006_model_quota"
down_revision = "0005_admin_console"
branch_labels = None
depends_on = None


def upgrade():
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "model_quota_windows" not in tables:
        op.create_table("model_quota_windows", sa.Column("id", sa.String(100), primary_key=True),
                        sa.Column("used", sa.Integer(), nullable=False),
                        sa.Column("known_cost", sa.Float(), nullable=False),
                        sa.Column("unknown_cost_requests", sa.Integer(), nullable=False))
    if "model_quota_leases" not in tables:
        op.create_table("model_quota_leases", sa.Column("id", sa.String(100), primary_key=True),
                        sa.Column("counter_id", sa.String(100), nullable=False),
                        sa.Column("remaining", sa.Integer(), nullable=False),
                        sa.Column("expires_at", sa.Float(), nullable=False))
        op.create_index("ix_model_quota_leases_counter_id", "model_quota_leases", ["counter_id"])
        op.create_index("ix_model_quota_leases_expires_at", "model_quota_leases", ["expires_at"])


def downgrade():
    op.drop_table("model_quota_leases")
    op.drop_table("model_quota_windows")
