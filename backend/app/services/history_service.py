import logging

from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from app.db.app_connection import get_app_engine

from app.repositories import history_repository as repository


logger = logging.getLogger(__name__)


class HistoryUnavailableError(RuntimeError):
    pass


def run_history_operation(operation, *args):

    try:

        with get_app_engine().begin() as connection:

            return operation(connection, *args)

    except repository.HistoryQuotaError:

        raise

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "History operation failed: %s",
            type(error).__name__
        )

        raise HistoryUnavailableError(
            "Query history is currently unavailable."
        ) from None


def record_query(
    user_id: UUID,
    payload: dict
) -> dict:

    return run_history_operation(
        repository.insert_history,
        user_id,
        payload
    )


def get_history(user_id: UUID) -> list[dict]:

    return run_history_operation(
        repository.list_history,
        user_id
    )


def get_entry(
    user_id: UUID,
    entry_id: UUID
) -> dict | None:

    return run_history_operation(
        repository.get_history_entry,
        user_id,
        entry_id
    )


def set_saved(
    user_id: UUID,
    entry_id: UUID,
    saved: bool
) -> dict | None:

    return run_history_operation(
        repository.update_saved_status,
        user_id,
        entry_id,
        saved
    )


def delete_entry(
    user_id: UUID,
    entry_id: UUID
) -> bool:

    return run_history_operation(
        repository.delete_history_entry,
        user_id,
        entry_id
    )
