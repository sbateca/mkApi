from domain.spi.visit_calendar_job_port import VisitCalendarJobPort
from infrastructure.configuration.settings import Settings
from infrastructure.output.calendar.google_calendar_adapter import GoogleCalendarAdapter
from infrastructure.output.postgresql.adapter.visit_calendar_job_adapter import (
    VisitCalendarJobAdapter,
)
from infrastructure.output.postgresql.mapper.visit_entity_mapper import (
    VisitEntityMapper,
)
from infrastructure.output.postgresql.repository.visit_calendar_job_repository import (
    VisitCalendarJobRepository,
)


def build_visit_calendar(settings: Settings) -> GoogleCalendarAdapter | None:
    secret = settings.google_calendar_client_secret
    refresh_token = settings.google_calendar_refresh_token
    if not (
        settings.google_calendar_id.strip()
        and settings.google_calendar_client_id.strip()
        and secret
        and secret.get_secret_value().strip()
        and refresh_token
        and refresh_token.get_secret_value().strip()
    ):
        return None

    return GoogleCalendarAdapter(
        settings.google_calendar_id,
        settings.google_calendar_client_id,
        secret.get_secret_value(),
        refresh_token.get_secret_value(),
        settings.visit_app_base_url,
        token_url=str(settings.google_calendar_token_url),
        calendar_url=str(settings.google_calendar_api_url),
    )


def build_visit_calendar_job_adapter() -> VisitCalendarJobPort:
    return VisitCalendarJobAdapter(VisitCalendarJobRepository(), VisitEntityMapper())
