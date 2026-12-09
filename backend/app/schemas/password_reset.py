from pydantic import BaseModel, SecretStr, field_validator

from app.schemas.auth import AuthEmailRequest
from app.security.otp_security import validate_otp
from app.security.password_security import validate_password


class RequestPasswordReset(AuthEmailRequest):
    pass


class CompletePasswordReset(AuthEmailRequest):

    otp: SecretStr
    new_password: SecretStr

    @field_validator("otp")
    @classmethod
    def check_otp(cls, value: SecretStr) -> SecretStr:

        if not validate_otp(value.get_secret_value()):
            raise ValueError("Invalid verification code.")

        return value

    @field_validator("new_password")
    @classmethod
    def check_password(cls, value: SecretStr) -> SecretStr:

        password = value.get_secret_value()

        if not 15 <= len(password) <= 128:
            raise ValueError(
                "Password must contain 15-128 characters."
            )

        if validate_password(password) is False:
            raise ValueError("Invalid password.")

        return value


class PasswordResetResponse(BaseModel):

    message: str
