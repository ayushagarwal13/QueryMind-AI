import logging

from sqlalchemy.exc import SQLAlchemyError

from app.db.app_connection import get_app_engine

from app.schemas.auth import (
    RegisterRequest,
    UserProfile
)

from app.security.password_security import (
    hash_password
)

from app.repositories.user_repository import (
    create_user
)


logger = logging.getLogger(__name__)


# =========================================
# AUTHENTICATION EXCEPTIONS
# =========================================

class DuplicateUserError(RuntimeError):

    pass


class RegistrationUnavailableError(RuntimeError):

    pass


# =========================================
# USER REGISTRATION
# =========================================

def register_user(
    request: RegisterRequest
) -> UserProfile:

    # Hash the password before acquiring
    # a database connection.

    password_hash = hash_password(
        request.password.get_secret_value()
    )

    try:

        engine = get_app_engine()

        with engine.begin() as connection:

            profile = create_user(

                connection=connection,

                name=request.name,

                email=request.email,

                password_hash=password_hash

            )

            if profile is None:

                raise DuplicateUserError(
                    "An account with this email already exists."
                )

        # Return only after the database
        # transaction has committed.

        return profile

    except DuplicateUserError:

        raise

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Registration database failure: %s",
            type(error).__name__
        )

        raise RegistrationUnavailableError(
            "Registration is currently unavailable."
        ) from None
