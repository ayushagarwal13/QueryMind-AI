from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    field_validator
)

from app.security.password_security import (
    validate_password,
    MAX_PASSWORD_LENGTH
)


# =========================================
# DEMO ACCOUNT CONFIGURATION
# =========================================

DEMO_EMAIL = "demo@querymind"


# =========================================
# STANDARD EMAIL REQUEST
# =========================================

class AuthEmailRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True
    )

    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):

        email = str(value).strip().lower()

        if len(email) > 254:

            raise ValueError(
                "Email address is too long."
            )

        return email


# =========================================
# USER REGISTRATION REQUEST
# =========================================

class RegisterRequest(AuthEmailRequest):

    name: str = Field(
        min_length=1,
        max_length=100
    )

    password: SecretStr

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value):

        if not isinstance(value, str):

            raise ValueError(
                "Name must be a string."
            )

        if "\x00" in value:

            raise ValueError(
                "Invalid name."
            )

        return value.strip()

    @field_validator("password")
    @classmethod
    def validate_registration_password(
        cls,
        value
    ):

        validate_password(
            value.get_secret_value()
        )

        return value


# =========================================
# USER LOGIN REQUEST
# =========================================

class LoginRequest(AuthEmailRequest):

    email: Literal[DEMO_EMAIL] | EmailStr

    password: SecretStr

    @field_validator("email", mode="before")
    @classmethod
    def normalize_login_email(cls, value):

        if not isinstance(value, str):

            raise ValueError(
                "Email must be a string."
            )

        return value.strip().lower()

    @field_validator("password")
    @classmethod
    def validate_login_password(cls, value):

        password = value.get_secret_value()

        if not password:

            raise ValueError(
                "Password cannot be empty."
            )

        if len(password) > MAX_PASSWORD_LENGTH:

            raise ValueError(
                "Password is too long."
            )

        return value


# =========================================
# PUBLIC USER PROFILE
# =========================================

class UserProfile(BaseModel):

    id: UUID

    name: str

    email: Literal[DEMO_EMAIL] | EmailStr

    created_at: datetime