from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from domain.model.visit import VisitSchedule
from domain.util.constants import CalendarSyncStatus
from infrastructure.output.postgresql.adapter.visit_calendar_job_adapter import (
    VisitCalendarJobAdapter,
)
from infrastructure.output.postgresql.adapter.visit_persistence_adapter import (
    VisitPersistenceAdapter,
)
from infrastructure.output.postgresql.entity.visit_record import VisitRecord
from infrastructure.output.postgresql.mapper.visit_entity_mapper import (
    VisitEntityMapper,
)


async def test_visit_adapter_maps_schedule_and_joined_record():
    starts_at = datetime(2026, 12, 3, 13, tzinfo=UTC)
    schedule = VisitSchedule(
        uuid4(), uuid4(), "Laboratorio", starts_at, starts_at + timedelta(hours=1)
    )
    visit_id = uuid4()

    async def create(entity):
        entity.id = visit_id
        entity.cancelled = False
        return VisitRecord(entity, "Cliente", "Recolector", starts_at)

    repository = MagicMock(create_visit=AsyncMock(side_effect=create))
    adapter = VisitPersistenceAdapter(repository, VisitEntityMapper())

    visit = await adapter.create_visit(schedule)

    assert visit.id == visit_id
    assert visit.schedule == schedule
    assert visit.client_name == "Cliente"
    assert visit.collector_name == "Recolector"
    assert visit.calendar_sync_status is CalendarSyncStatus.PENDING


async def test_calendar_job_adapter_maps_claim_and_persists_only_the_claimed_revision():
    visit_id = uuid4()
    record = object()
    visit = MagicMock(id=visit_id)
    repository = MagicMock(finish=AsyncMock())
    repository.claim.return_value.__aenter__.return_value = (record, 7)
    mapper = MagicMock(to_domain=MagicMock(return_value=visit))
    adapter = VisitCalendarJobAdapter(repository, mapper)

    async with adapter.claim(visit_id) as job:
        assert job.visit is visit
        await adapter.finish(job, None)
        repository.claim.return_value.__aexit__.assert_not_awaited()

    mapper.to_domain.assert_called_once_with(record)
    repository.finish.assert_awaited_once_with(visit_id, 7, None)
    repository.claim.return_value.__aexit__.assert_awaited_once()
