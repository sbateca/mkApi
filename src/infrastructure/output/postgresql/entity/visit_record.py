from dataclasses import dataclass
from datetime import datetime

from infrastructure.output.postgresql.entity.visit_entity import VisitEntity


@dataclass(frozen=True)
class VisitRecord:
    entity: VisitEntity
    client_name: str
    collector_name: str
    available_at: datetime | None
