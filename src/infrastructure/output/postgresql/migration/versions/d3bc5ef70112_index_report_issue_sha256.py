"""Index official PDF hashes for file-only verification."""

from alembic import op

revision = "d3bc5ef70112"
down_revision = "c2ab4de6f801"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_report_issues_sha256", "report_issues", ["sha256"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_report_issues_sha256", table_name="report_issues")
