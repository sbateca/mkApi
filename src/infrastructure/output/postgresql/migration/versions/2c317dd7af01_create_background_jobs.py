"""Move durable calendar work into background_jobs."""

import sqlalchemy as sa
from alembic import op

revision = "2c317dd7af01"
down_revision = "e47dc8a62f04"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "background_jobs",
        sa.Column("kind", sa.String(80), primary_key=True),
        sa.Column("subject_id", sa.Uuid(), primary_key=True),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True)),
    )
    op.create_index(
        "ix_background_jobs_kind_available_at",
        "background_jobs",
        ["kind", "available_at"],
    )
    op.execute(
        """
        INSERT INTO background_jobs (kind, subject_id, revision, available_at)
        SELECT 'visit.calendar_sync_requested', id, 1, calendar_sync_at
        FROM visits
        WHERE calendar_sync_at IS NOT NULL
        """
    )
    op.drop_index("ix_visits_calendar_sync_at", table_name="visits")
    op.drop_column("visits", "calendar_sync_at")


def downgrade() -> None:
    op.add_column("visits", sa.Column("calendar_sync_at", sa.DateTime(timezone=True)))
    op.execute(
        """
        UPDATE visits SET calendar_sync_at = background_jobs.available_at
        FROM background_jobs
        WHERE background_jobs.kind = 'visit.calendar_sync_requested'
          AND background_jobs.subject_id = visits.id
        """
    )
    op.create_index("ix_visits_calendar_sync_at", "visits", ["calendar_sync_at"])
    op.drop_table("background_jobs")
