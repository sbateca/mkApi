from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    report_pdf_bucket: str | None = None
    report_pdf_region: str = "us-east-1"
    report_pdf_endpoint_url: str | None = None
    report_verification_base_url: AnyHttpUrl = AnyHttpUrl("http://localhost:8000")

    report_verification_turnstile_required: bool = False
    report_verification_turnstile_site_key: str = ""
    report_verification_turnstile_secret_key: SecretStr | None = None
    report_verification_turnstile_hostname: str = ""

    @property
    def report_turnstile_enabled(self) -> bool:
        return bool(
            self.report_verification_turnstile_required
            or self.report_verification_turnstile_site_key.strip()
            or self.report_verification_turnstile_secret_key
        )

    @property
    def report_turnstile_configured(self) -> bool:
        secret = self.report_verification_turnstile_secret_key
        return bool(
            self.report_verification_turnstile_site_key.strip()
            and secret
            and secret.get_secret_value().strip()
        )

    turnstile_required: bool = False
    turnstile_secret_key: SecretStr | None = None
    turnstile_hostname: str = ""
    turnstile_siteverify_url: AnyHttpUrl = AnyHttpUrl(
        "https://challenges.cloudflare.com/turnstile/v0/siteverify"
    )

    celery_broker_url: str | None = None

    google_calendar_token_url: AnyHttpUrl = AnyHttpUrl(
        "https://oauth2.googleapis.com/token"
    )
    google_calendar_api_url: AnyHttpUrl = AnyHttpUrl(
        "https://www.googleapis.com/calendar/v3/calendars"
    )
    google_calendar_id: str = ""
    google_calendar_client_id: str = ""
    google_calendar_client_secret: SecretStr | None = None
    google_calendar_refresh_token: SecretStr | None = None
    visit_app_base_url: str = ""

    database_url: str
    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    jwt_expiration_seconds: int = Field(default=900, gt=0)
    refresh_token_expiration_seconds: int = Field(default=2592000, gt=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
