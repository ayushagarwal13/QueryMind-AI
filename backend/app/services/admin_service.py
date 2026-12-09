import logging

from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from app.db.app_connection import get_app_engine

from app.repositories import admin_repository as repo


logger = logging.getLogger(__name__)


class AdminUnavailableError(RuntimeError):
    pass


def admin_operation(
    actor_id: UUID,
    operation,
    *args
):

    try:

        with get_app_engine().begin() as connection:

            repo.require_admin(
                connection,
                actor_id
            )

            return operation(
                connection,
                *args
            )

    except repo.AdminAccessDeniedError:

        raise

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Admin operation failed: %s",
            type(error).__name__
        )

        raise AdminUnavailableError(
            "Administration is currently unavailable."
        ) from None


def check_admin_access(actor_id: UUID) -> bool:

    try:

        admin_operation(
            actor_id,
            lambda connection: None
        )

        return True

    except repo.AdminAccessDeniedError:

        return False


def get_summary(actor_id: UUID) -> dict:

    return admin_operation(
        actor_id,
        repo.get_platform_summary
    )


def get_users(
    actor_id: UUID,
    limit: int,
    offset: int
) -> dict:

    return admin_operation(
        actor_id,
        repo.list_users,
        limit + 1,
        offset
    )


def get_events(
    actor_id: UUID,
    limit: int
) -> list[dict]:

    return admin_operation(
        actor_id,
        repo.list_audit_events,
        limit
    )


def change_account_status(
    actor_id: UUID,
    target_id: UUID,
    active: bool
) -> dict | None:

    return admin_operation(
        actor_id,
        repo.set_account_active,
        actor_id,
        target_id,
        active
    )


def revoke_account_sessions(
    actor_id: UUID,
    target_id: UUID
) -> dict | None:

    return admin_operation(
        actor_id,
        repo.force_logout,
        actor_id,
        target_id
    )
