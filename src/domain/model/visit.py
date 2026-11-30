from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from domain.util.constants import CalendarSyncStatus


@dataclass(frozen=True)
class VisitSchedule:
    client_id: UUID
    collector_id: UUID
    location: str
    starts_at: datetime
    ends_at: datetime


@dataclass(frozen=True)
class Visit:
    id: UUID
    schedule: VisitSchedule
    client_name: str
    collector_name: str
    cancelled: bool
    calendar_sync_status: CalendarSyncStatus

    @property
    def calendar_event_id(self) -> str:
        return self.id.hex
