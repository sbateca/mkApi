from domain.exception.domain_exception import DomainError
from domain.util.constants import (
    VISIT_CANCELLED_MESSAGE,
    VISIT_COLLECTOR_NOT_FOUND_MESSAGE,
    VISIT_NOT_FOUND_MESSAGE,
)


class VisitNotFoundError(DomainError):
    def __init__(self):
        super().__init__(VISIT_NOT_FOUND_MESSAGE)


class VisitCancelledError(DomainError):
    def __init__(self):
        super().__init__(VISIT_CANCELLED_MESSAGE)


class VisitCollectorNotFoundError(DomainError):
    def __init__(self):
        super().__init__(VISIT_COLLECTOR_NOT_FOUND_MESSAGE)
