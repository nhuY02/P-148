"""Add app_users and leads tables.

Revision ID: 0003_add_app_users_and_leads
Revises: 0002_conversation_owner
"""

import sqlalchemy as sa
from alembic import op

revision = "0003_add_app_users_and_leads"
down_revision = "0002_conversation_owner"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    # 1. Clean up legacy foreign key from conversations to app_users if present
    if "conversations" in tables:
        fks = inspector.get_foreign_keys("conversations")
        for fk in fks:
            if fk.get("referred_table") == "app_users":
                op.drop_constraint(fk["name"], "conversations", type_="foreignkey")

    # 2. Handle legacy empty leads table from src runtime
    if "leads" in tables:
        lead_cols = {col["name"] for col in inspector.get_columns("leads")}
        if "lead_id" in lead_cols and "id" not in lead_cols:
            op.drop_table("leads")
            tables.remove("leads")

    # 3. Create or adapt app_users table
    if "app_users" not in tables:
        op.create_table(
            "app_users",
            sa.Column("id", sa.String(length=100), primary_key=True, nullable=False),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("hashed_password", sa.String(length=255), nullable=False),
            sa.Column("full_name", sa.String(length=255), nullable=True),
            sa.Column("role", sa.String(length=20), server_default="customer", nullable=False),
            sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.CheckConstraint("role IN ('customer', 'staff')", name="ck_app_users_role"),
        )
        op.create_index("ix_app_users_email", "app_users", ["email"], unique=True)
    else:
        user_cols = {col["name"] for col in inspector.get_columns("app_users")}
        if "is_active" not in user_cols:
            op.add_column("app_users", sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False))
        if "updated_at" not in user_cols:
            op.add_column("app_users", sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False))
        if bind.dialect.name == "postgresql":
            with op.batch_alter_table("app_users") as batch:
                batch.alter_column("id", type_=sa.String(100), existing_nullable=False)
                batch.alter_column("full_name", type_=sa.String(255), existing_nullable=True)

    # 4. Create leads table
    if "leads" not in tables:
        op.create_table(
            "leads",
            sa.Column("id", sa.String(length=100), primary_key=True, nullable=False),
            sa.Column("user_id", sa.String(length=100), sa.ForeignKey("app_users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("conversation_id", sa.String(length=100), sa.ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True),
            sa.Column("kind", sa.String(length=50), server_default="purchase_advice", nullable=False),
            sa.Column("vehicle_id", sa.String(length=100), nullable=False),
            sa.Column("preferred_branch_id", sa.String(length=100), nullable=True),
            sa.Column("customer_name", sa.String(length=255), nullable=True),
            sa.Column("customer_phone", sa.String(length=50), nullable=True),
            sa.Column("amount_vnd", sa.Float(), server_default="0", nullable=False),
            sa.Column("months", sa.Integer(), nullable=True),
            sa.Column("estimated_monthly_payment_vnd", sa.Float(), nullable=True),
            sa.Column("conversation_summary", sa.Text(), nullable=True),
            sa.Column("review_note", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=30), server_default="pending_review", nullable=False),
            sa.Column("reviewed_by", sa.String(length=100), sa.ForeignKey("app_users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.CheckConstraint(
                "status IN ('pending_review', 'approved', 'rejected', 'confirmed', 'needs_info')",
                name="ck_leads_status",
            ),
        )
        op.create_index("ix_leads_user_id", "leads", ["user_id"], unique=False)
        op.create_index("ix_leads_user_id_created_at", "leads", ["user_id", "created_at"], unique=False)
        op.create_index("ix_leads_status_created_at", "leads", ["status", "created_at"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "leads" in tables:
        indexes = {idx["name"] for idx in inspector.get_indexes("leads")}
        if "ix_leads_status_created_at" in indexes:
            op.drop_index("ix_leads_status_created_at", table_name="leads")
        if "ix_leads_user_id_created_at" in indexes:
            op.drop_index("ix_leads_user_id_created_at", table_name="leads")
        if "ix_leads_user_id" in indexes:
            op.drop_index("ix_leads_user_id", table_name="leads")
        op.drop_table("leads")

    if "app_users" in tables:
        indexes = {idx["name"] for idx in inspector.get_indexes("app_users")}
        if "ix_app_users_email" in indexes:
            op.drop_index("ix_app_users_email", table_name="app_users")
        op.drop_table("app_users")
