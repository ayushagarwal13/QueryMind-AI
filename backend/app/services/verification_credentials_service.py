import logging

from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from app.db.app_connection import get_app_engine
from app.repositories.user_repository import get_user_by_email
from app.security.password_security import verify_password
from app.services.session_service import DUMMY_PASSWORD_HASH

logger = logging.getLogger(__name__)


class InvalidVerificationCredentialsError(RuntimeError):
    pass


class VerificationCredentialsUnavailableError(RuntimeError):
    pass


def require_verification_credentials(
    email: str,
    password: str
) -> UUID:

    try:

        engine = get_app_engine()

        with engine.connect() as connection:

            user = get_user_by_email(connection, email)

        password_hash = (
            user.password_hash
            if user is not None
            else DUMMY_PASSWORD_HASH
        )

        valid_password = verify_password(
            password,
            password_hash
        )

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Verification credentials check failed: %s",
            type(error).__name__
        )

        raise VerificationCredentialsUnavailableError(
            "Account verification is currently unavailable."
        ) from None

    if (
        user is None
        or not valid_password
        or not user.is_active
    ):

        raise InvalidVerificationCredentialsError(
            "Invalid email or password."
        )

    return user.profile.id
