"""Create the selected app runtime schema.

Revision ID: 0001_pipeline_schema_baseline
Revises:
"""
from alembic import op

from app.persistence import Base

revision = "0001_pipeline_schema_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Idempotent baseline also stamps installations previously initialized by
    # app.persistence.create_all(); subsequent schema changes use new revisions.
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
