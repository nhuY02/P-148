"""Persist enrolled trial participants, allowlisted activity and feedback."""
from alembic import op
import sqlalchemy as sa

revision = "0010_trial_monitoring"
down_revision = "0009_account_password_change"
branch_labels = None
depends_on = None


def upgrade():
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "trial_participants" not in tables:
        op.create_table("trial_participants",
            sa.Column("user_id", sa.String(100), sa.ForeignKey("app_users.id"), primary_key=True),
            sa.Column("active", sa.Boolean(), nullable=False),
            sa.Column("enrolled_at", sa.DateTime(), nullable=False))
    if "trial_events" not in tables:
        op.create_table("trial_events",
            sa.Column("user_id", sa.String(100), sa.ForeignKey("trial_participants.user_id"), primary_key=True),
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("name", sa.String(40), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False))
        op.create_index("ix_trial_events_time_user", "trial_events", ["created_at", "user_id"])
    if "trial_feedback" not in tables:
        op.create_table("trial_feedback",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(100), sa.ForeignKey("trial_participants.user_id"), nullable=False),
            sa.Column("category", sa.String(20), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("rating", sa.Integer(), nullable=True),
            sa.Column("status", sa.String(20), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.CheckConstraint("status IN ('open', 'in_progress', 'resolved')", name="ck_trial_feedback_status"),
            sa.CheckConstraint("category IN ('feedback', 'bug')", name="ck_trial_feedback_category"),
            sa.CheckConstraint("rating IS NULL OR (rating >= 1 AND rating <= 5)", name="ck_trial_feedback_rating"))
        op.create_index("ix_trial_feedback_user_id", "trial_feedback", ["user_id"])


def downgrade():
    for name in ("trial_feedback", "trial_events", "trial_participants"):
        op.drop_table(name)
