"""Add admin role, audit log and bug reports."""

import sqlalchemy as sa
from alembic import op

revision = "0005_admin_console"
down_revision = "0004_add_notifications"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    role_checks = {item.get("name"): item.get("sqltext", "") for item in inspector.get_check_constraints("app_users")}
    if "admin" not in role_checks.get("ck_app_users_role", ""):
        with op.batch_alter_table("app_users") as batch:
            if "ck_app_users_role" in role_checks:
                batch.drop_constraint("ck_app_users_role", type_="check")
            batch.create_check_constraint("ck_app_users_role", "role IN ('customer', 'staff', 'admin')")

    if "bug_reports" not in tables:
        op.create_table(
            "bug_reports",
            sa.Column("id", sa.String(100), primary_key=True),
            sa.Column("reporter_user_id", sa.String(100), sa.ForeignKey("app_users.id"), nullable=False),
            sa.Column("title", sa.String(200), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("status", sa.String(20), server_default="open", nullable=False),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.CheckConstraint("status IN ('open', 'in_progress', 'resolved')", name="ck_bug_reports_status"),
        )
    bug_indexes = {index["name"] for index in sa.inspect(bind).get_indexes("bug_reports")}
    if "ix_bug_reports_reporter_user_id" not in bug_indexes:
        op.create_index("ix_bug_reports_reporter_user_id", "bug_reports", ["reporter_user_id"])

    if "audit_logs" not in tables:
        op.create_table(
            "audit_logs",
            sa.Column("id", sa.String(100), primary_key=True),
            sa.Column("actor_user_id", sa.String(100), sa.ForeignKey("app_users.id"), nullable=True),
            sa.Column("action", sa.String(100), nullable=False),
            sa.Column("target_type", sa.String(50), nullable=False),
            sa.Column("target_id", sa.String(100), nullable=True),
            sa.Column("details", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        )
    audit_indexes = {index["name"] for index in sa.inspect(bind).get_indexes("audit_logs")}
    if "ix_audit_logs_actor_user_id" not in audit_indexes:
        op.create_index("ix_audit_logs_actor_user_id", "audit_logs", ["actor_user_id"])


def downgrade() -> None:
    op.drop_index("ix_audit_logs_actor_user_id", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("ix_bug_reports_reporter_user_id", table_name="bug_reports")
    op.drop_table("bug_reports")
    with op.batch_alter_table("app_users") as batch:
        batch.drop_constraint("ck_app_users_role", type_="check")
        batch.create_check_constraint("ck_app_users_role", "role IN ('customer', 'staff')")
