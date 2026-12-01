from dataclasses import dataclass

from domain.model.visit import Visit


@dataclass(frozen=True)
class VisitCalendarJob:
    visit: Visit
    revision: int
