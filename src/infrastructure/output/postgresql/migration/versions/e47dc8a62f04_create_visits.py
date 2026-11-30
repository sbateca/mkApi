"""Add collection visits and their pending calendar sync."""

import sqlalchemy as sa
from alembic import op

revision = "e47dc8a62f04"
down_revision = "d3bc5ef70112"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "visits",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("client_id", sa.Uuid(), sa.ForeignKey("clients.id"), nullable=False),
        sa.Column("collector_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("location", sa.String(250), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cancelled", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("calendar_sync_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("id", "client_id", name="uq_visits_id_client"),
        sa.CheckConstraint("ends_at > starts_at", name="ck_visits_interval"),
    )
    for name in ("client_id", "collector_id", "calendar_sync_at"):
        op.create_index(f"ix_visits_{name}", "visits", [name])
    op.add_column("samples", sa.Column("visit_id", sa.Uuid()))
    op.create_index("ix_samples_visit_id", "samples", ["visit_id"])
    op.create_foreign_key(
        "fk_samples_visit_client",
        "samples",
        "visits",
        ["visit_id", "client_id"],
        ["id", "client_id"],
    )


def downgrade() -> None:
    op.drop_constraint("fk_samples_visit_client", "samples", type_="foreignkey")
    op.drop_index("ix_samples_visit_id", table_name="samples")
    op.drop_column("samples", "visit_id")
    op.drop_table("visits")
