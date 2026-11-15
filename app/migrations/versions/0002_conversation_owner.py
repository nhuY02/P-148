"""Add an owner binding to saved conversations.

Revision ID: 0002_conversation_owner
Revises: 0001_pipeline_schema_baseline
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_conversation_owner"
down_revision = "0001_pipeline_schema_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("conversations")}
    if "owner_id" not in columns:
        op.add_column("conversations", sa.Column("owner_id", sa.String(length=100), nullable=True))
    indexes = {index["name"] for index in sa.inspect(bind).get_indexes("conversations")}
    if "ix_conversations_owner_id" not in indexes:
        op.create_index("ix_conversations_owner_id", "conversations", ["owner_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    indexes = {index["name"] for index in inspector.get_indexes("conversations")}
    if "ix_conversations_owner_id" in indexes:
        op.drop_index("ix_conversations_owner_id", table_name="conversations")
    columns = {column["name"] for column in sa.inspect(bind).get_columns("conversations")}
    if "owner_id" in columns:
        with op.batch_alter_table("conversations") as batch:
            batch.drop_column("owner_id")
