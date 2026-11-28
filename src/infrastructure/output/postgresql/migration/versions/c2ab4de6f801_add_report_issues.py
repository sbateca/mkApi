"""Store approved report snapshots and PDF verification metadata."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c2ab4de6f801"
down_revision = "a0eb1c2d3f45"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "report_issues",
        sa.Column("code", sa.Uuid(), primary_key=True),
        sa.Column("report_id", sa.Uuid(), sa.ForeignKey("reports.id"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("snapshot", postgresql.JSONB(), nullable=False),
        sa.Column("sha256", sa.String(64)),
        sa.Column("issued_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("report_id", "version", name="uq_report_issue_version"),
    )


def downgrade() -> None:
    op.drop_table("report_issues")
