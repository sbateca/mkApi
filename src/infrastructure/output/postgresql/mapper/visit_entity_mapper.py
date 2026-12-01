from domain.model.visit import Visit, VisitSchedule
from domain.util.constants import CalendarSyncStatus
from infrastructure.output.postgresql.entity.visit_entity import VisitEntity
from infrastructure.output.postgresql.entity.visit_record import VisitRecord


class VisitEntityMapper:
    def to_entity(self, schedule: VisitSchedule) -> VisitEntity:
        return VisitEntity(
            client_id=schedule.client_id,
            collector_id=schedule.collector_id,
            location=schedule.location,
            starts_at=schedule.starts_at,
            ends_at=schedule.ends_at,
        )

    def to_domain(self, record: VisitRecord) -> Visit:
        entity = record.entity
        return Visit(
            id=entity.id,
            schedule=VisitSchedule(
                client_id=entity.client_id,
                collector_id=entity.collector_id,
                location=entity.location,
                starts_at=entity.starts_at,
                ends_at=entity.ends_at,
            ),
            client_name=record.client_name,
            collector_name=record.collector_name,
            cancelled=entity.cancelled,
            calendar_sync_status=(
                CalendarSyncStatus.SYNCED
                if record.available_at is None
                else CalendarSyncStatus.PENDING
            ),
        )
