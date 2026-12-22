import logging
import secrets

from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.exc import SQLAlchemyError

from app.db.app_connection import get_app_engine

from app.schemas.auth import (
    LoginRequest,
    UserProfile
)

from app.repositories.user_repository import (
    get_user_by_email
)

from app.repositories.session_repository import (
    create_session,
    get_session_user,
    revoke_session
)

from app.security.password_security import (
    hash_password,
    verify_password
)

from app.security.session_security import (
    generate_session_token,
    is_valid_session_token,
    hash_session_token
)


logger = logging.getLogger(__name__)


SESSION_TTL_SECONDS = 604800


# Random dummy password guaranteed to satisfy
# the configured password complexity requirements.

DUMMY_PASSWORD_HASH = hash_password(
    "Aa1!" + secrets.token_urlsafe(32)
)


class InvalidCredentialsError(RuntimeError):
    pass


class EmailVerificationRequiredError(RuntimeError):
    pass


class SessionUnavailableError(RuntimeError):
    pass


@dataclass(frozen=True)
class LoginResult:

    profile: UserProfile

    expires_at: datetime

    session_token: str = field(repr=False)


# =========================================
# USER LOGIN
# =========================================

def login_user(request: LoginRequest) -> LoginResult:

    try:

        engine = get_app_engine()

        with engine.connect() as connection:

            user = get_user_by_email(
                connection,
                str(request.email)
            )

        password_hash = (
            user.password_hash
            if user is not None
            else DUMMY_PASSWORD_HASH
        )

        valid_password = verify_password(
            request.password.get_secret_value(),
            password_hash
        )

        if (
            user is None
            or not valid_password
            or not user.is_active
        ):

            raise InvalidCredentialsError(
                "Invalid email or password."
            )

        if user.email_verified_at is None:

            raise EmailVerificationRequiredError(
                "Email verification required."
            )

        session_token = generate_session_token()

        token_hash = hash_session_token(
            session_token
        )

        with engine.begin() as connection:

            expires_at = create_session(
                connection=connection,
                user_id=user.profile.id,
                token_hash=token_hash,
                expected_password_hash=user.password_hash,
                ttl_seconds=SESSION_TTL_SECONDS
            )

            if expires_at is None:

                raise InvalidCredentialsError(
                    "Invalid email or password."
                )

        return LoginResult(
            profile=user.profile,
            expires_at=expires_at,
            session_token=session_token
        )

    except (
        InvalidCredentialsError,
        EmailVerificationRequiredError
    ):

        raise

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Login service failure: %s",
            type(error).__name__
        )

        raise SessionUnavailableError(
            "Authentication is currently unavailable."
        ) from None


# =========================================
# SESSION AUTHENTICATION
# =========================================

def authenticate_session(
    session_token: str
) -> UserProfile | None:

    if not is_valid_session_token(session_token):

        return None

    try:

        token_hash = hash_session_token(
            session_token
        )

        engine = get_app_engine()

        with engine.connect() as connection:

            return get_session_user(
                connection,
                token_hash
            )

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Session authentication failure: %s",
            type(error).__name__
        )

        raise SessionUnavailableError(
            "Authentication is currently unavailable."
        ) from None


# =========================================
# USER LOGOUT
# =========================================

def logout_user(session_token: str) -> bool:

    if not is_valid_session_token(session_token):

        return False

    try:

        token_hash = hash_session_token(
            session_token
        )

        engine = get_app_engine()

        with engine.begin() as connection:

            revoked = revoke_session(
                connection,
                token_hash
            )

        return revoked

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Logout service failure: %s",
            type(error).__name__
        )

        raise SessionUnavailableError(
            "Authentication is currently unavailable."
        ) from None
