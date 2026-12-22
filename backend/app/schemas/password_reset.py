from pydantic import (
    BaseModel,
    SecretStr,
    field_validator
)

from app.schemas.auth import AuthEmailRequest

from app.security.otp_security import validate_otp

from app.security.password_security import validate_password


# =========================================
# REQUEST PASSWORD RESET
# =========================================

class RequestPasswordReset(AuthEmailRequest):

    pass


# =========================================
# COMPLETE PASSWORD RESET
# =========================================

class CompletePasswordReset(AuthEmailRequest):

    otp: SecretStr

    new_password: SecretStr

    @field_validator("otp")
    @classmethod
    def check_otp(
        cls,
        value: SecretStr
    ) -> SecretStr:

        if not validate_otp(
            value.get_secret_value()
        ):

            raise ValueError(
                "Invalid verification code."
            )

        return value

    @field_validator("new_password")
    @classmethod
    def check_password(
        cls,
        value: SecretStr
    ) -> SecretStr:

        validate_password(
            value.get_secret_value()
        )

        return value


# =========================================
# PASSWORD RESET RESPONSE
# =========================================

class PasswordResetResponse(BaseModel):

    message: str
