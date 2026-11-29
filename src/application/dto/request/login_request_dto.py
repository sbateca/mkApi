from pydantic import BaseModel, Field, field_validator

from application.util.constants import (
    CHALLENGE_VERIFICATION_TOKEN_ALIAS,
    CHALLENGE_VERIFICATION_TOKEN_MAX_LENGTH,
    LoginRequestError,
)


class LoginRequestDto(BaseModel):
    username: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=1, max_length=150)
    turnstile_token: str | None = Field(
        default=None,
        alias=CHALLENGE_VERIFICATION_TOKEN_ALIAS,
        min_length=1,
        max_length=CHALLENGE_VERIFICATION_TOKEN_MAX_LENGTH,
    )

    @field_validator("username")
    @classmethod
    def username_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError(LoginRequestError.BLANK_USERNAME.value)
        return value
