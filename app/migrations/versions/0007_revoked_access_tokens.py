"""Persist logout revocations across workers and restarts."""
import sqlalchemy as sa
from alembic import op

revision = "0007_revoked_access_tokens"
down_revision = "0006_model_quota"
branch_labels = None
depends_on = None


def upgrade():
    if "revoked_access_tokens" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table("revoked_access_tokens",
                        sa.Column("token_hash", sa.String(64), primary_key=True),
                        sa.Column("expires_at", sa.Float(), nullable=False))
        op.create_index("ix_revoked_access_tokens_expires_at", "revoked_access_tokens", ["expires_at"])


def downgrade():
    op.drop_table("revoked_access_tokens")
