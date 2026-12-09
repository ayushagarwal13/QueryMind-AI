import os

from uuid import UUID, uuid4

import pytest

from sqlalchemy import text

from app.db.app_connection import get_app_engine

from app.repositories import history_repository as repo


@pytest.mark.skipif(
    os.getenv("QUERYMIND_RUN_DB_TESTS") != "1",
    reason="Explicit database integration opt-in required."
)
def test_live_workspace_database():

    engine = get_app_engine()

    with engine.connect() as connection:

        transaction = connection.begin()

        try:

            def create_test_user():

                return connection.execute(
                    text("""
                        INSERT INTO app_data.users (
                            full_name,
                            email,
                            password_hash,
                            email_verified_at
                        )
                        VALUES (
                            'Workspace Integration Test',
                            :email,
                            'test-only-password-hash',
                            NOW()
                        )
                        RETURNING id
                    """),
                    {
                        "email": (
                            f"workspace-{uuid4().hex}"
                            "@example.com"
                        )
                    }
                ).scalar_one()

            owner = create_test_user()

            outsider = create_test_user()

            payload = {
                "question": "Count customers",
                "status": "success",
                "pipeline_latency_ms": 50.0,
                "result": {
                    "row_count": 1,
                    "rows": [[5000]]
                }
            }

            entry = repo.insert_history(
                connection,
                owner,
                payload
            )

            entry_id = UUID(entry["id"])

            retrieved = repo.get_history_entry(
                connection,
                owner,
                entry_id
            )

            assert retrieved["result"]["rows"] == [
                [5000]
            ]

            summary = repo.list_history(
                connection,
                owner
            )

            assert len(summary) == 1

            assert summary[0]["result"] == {
                "row_count": 1
            }

            # Cross-account data isolation.

            assert repo.list_history(
                connection,
                outsider
            ) == []

            assert repo.get_history_entry(
                connection,
                outsider,
                entry_id
            ) is None

            assert repo.update_saved_status(
                connection,
                outsider,
                entry_id,
                True
            ) is None

            assert repo.delete_history_entry(
                connection,
                outsider,
                entry_id
            ) is False

            # Bookmark preservation.

            assert repo.update_saved_status(
                connection,
                owner,
                entry_id,
                True
            ) == {
                "saved": True,
                "retained": True
            }

            for number in range(55):

                repo.insert_history(
                    connection,
                    owner,
                    {
                        **payload,
                        "question": f"Test query {number}"
                    }
                )

            history = repo.list_history(
                connection,
                owner
            )

            assert len(history) == 51

            saved = [
                item
                for item in history
                if item["saved"]
            ]

            assert len(saved) == 1

            assert saved[0]["id"] == str(entry_id)

            # Maximum saved-result quota.

            unsaved = [
                item
                for item in history
                if not item["saved"]
            ]

            for item in unsaved[:19]:

                repo.update_saved_status(
                    connection,
                    owner,
                    UUID(item["id"]),
                    True
                )

            with pytest.raises(repo.HistoryQuotaError):

                repo.update_saved_status(
                    connection,
                    owner,
                    UUID(unsaved[19]["id"]),
                    True
                )

            # Owner can delete their own result.

            assert repo.delete_history_entry(
                connection,
                owner,
                entry_id
            ) is True

            assert repo.get_history_entry(
                connection,
                owner,
                entry_id
            ) is None

        finally:

            transaction.rollback()
