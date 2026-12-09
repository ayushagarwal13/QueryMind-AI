from uuid import UUID

from pydantic import (
    BaseModel,
    SecretStr,
    field_validator
)

from app.schemas.auth import LoginRequest
from app.security.otp_security import validate_otp


class RequestVerificationRequest(LoginRequest):
    pass


class VerifyEmailRequest(LoginRequest):

    challenge_id: UUID

    otp: SecretStr

    @field_validator("otp")
    @classmethod
    def check_otp(cls, value: SecretStr) -> SecretStr:

        if not validate_otp(value.get_secret_value()):

            raise ValueError(
                "Verification code must contain six digits."
            )

        return value


class VerificationChallengeResponse(BaseModel):

    challenge_id: UUID

    message: str

    valid_for_seconds: int

    resend_cooldown_seconds: int


class VerificationResponse(BaseModel):

    verified: bool

    message: str
