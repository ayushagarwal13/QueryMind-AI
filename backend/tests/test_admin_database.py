import hashlib
import os

from uuid import uuid4

import pytest

from sqlalchemy import text

from app.db.app_connection import get_app_engine

from app.repositories import admin_repository as repo

from app.repositories.session_repository import (
    create_session,
    get_session_user
)


@pytest.mark.skipif(
    os.getenv("QUERYMIND_RUN_DB_TESTS") != "1",
    reason="Database integration opt-in required."
)
def test_live_administration():

    with get_app_engine().connect() as connection:

        transaction = connection.begin()

        try:

            admin_id = connection.execute(
                text("""
                    SELECT id
                    FROM app_data.users
                    WHERE role = 'admin'
                      AND is_active = TRUE
                      AND email_verified_at IS NOT NULL
                    LIMIT 1
                """)
            ).scalar_one_or_none()

            assert admin_id is not None, (
                "Create the verified admin account first."
            )

            # Administrator privileges must not be
            # assignable by the application DB role.

            for privilege in ("INSERT", "UPDATE"):

                allowed = connection.execute(
                    text("""
                        SELECT has_column_privilege(
                            current_user,
                            'app_data.users',
                            'role',
                            :privilege
                        )
                    """),
                    {"privilege": privilege}
                ).scalar_one()

                assert allowed is False

            # Audit log must not support ordinary
            # application-level update or deletion.

            for privilege in ("UPDATE", "DELETE"):

                allowed = connection.execute(
                    text("""
                        SELECT has_table_privilege(
                            current_user,
                            'app_data.audit_events',
                            :privilege
                        )
                    """),
                    {"privilege": privilege}
                ).scalar_one()

                assert allowed is False

            repo.require_admin(
                connection,
                admin_id
            )

            test_user = connection.execute(
                text("""
                    INSERT INTO app_data.users (
                        full_name,
                        email,
                        password_hash,
                        email_verified_at
                    )
                    VALUES (
                        'Admin Integration Test',
                        :email,
                        'test-password-hash',
                        NOW()
                    )
                    RETURNING id
                """),
                {
                    "email": (
                        f"admin-test-{uuid4().hex}"
                        "@example.com"
                    )
                }
            ).scalar_one()

            with pytest.raises(
                repo.AdminAccessDeniedError
            ):

                repo.require_admin(
                    connection,
                    test_user
                )

            # Administrator accounts are protected.

            assert repo.lock_managed_account(
                connection,
                admin_id
            ) is None

            token_hash = hashlib.sha256(
                uuid4().bytes
            ).hexdigest()

            assert create_session(
                connection,
                test_user,
                token_hash,
                "test-password-hash",
                3600
            ) is not None

            assert get_session_user(
                connection,
                token_hash
            ) is not None

            # Test forced logout.

            assert repo.force_logout(
                connection,
                admin_id,
                test_user
            ) == {
                "revoked_sessions": 1
            }

            assert get_session_user(
                connection,
                token_hash
            ) is None

            # Create another temporary session.

            new_hash = hashlib.sha256(
                uuid4().bytes
            ).hexdigest()

            assert create_session(
                connection,
                test_user,
                new_hash,
                "test-password-hash",
                3600
            ) is not None

            # Suspension must revoke sessions.

            result = repo.set_account_active(
                connection,
                admin_id,
                test_user,
                False
            )

            assert result == {
                "is_active": False,
                "revoked_sessions": 1
            }

            assert get_session_user(
                connection,
                new_hash
            ) is None

            assert create_session(
                connection,
                test_user,
                "a" * 64,
                "test-password-hash",
                3600
            ) is None

            # Reactivation must not restore old sessions.

            result = repo.set_account_active(
                connection,
                admin_id,
                test_user,
                True
            )

            assert result["is_active"] is True

            assert get_session_user(
                connection,
                new_hash
            ) is None

            # Verify genuine audit events.

            events = connection.execute(
                text("""
                    SELECT event_type
                    FROM app_data.audit_events
                    WHERE target_user_id = :user_id
                """),
                {"user_id": test_user}
            ).scalars().all()

            assert {
                "account_registered",
                "session_created",
                "session_revoked",
                "admin_sessions_revoked",
                "admin_account_suspended",
                "admin_account_reactivated"
            }.issubset(set(events))

            summary = repo.get_platform_summary(
                connection
            )

            assert summary["registered_users"] >= 2

            directory = repo.list_users(
                connection,
                26,
                0
            )

            assert len(directory["users"]) <= 25

            for user in directory["users"]:

                assert "password_hash" not in user
                assert "token_hash" not in user

            assert len(
                repo.list_audit_events(
                    connection,
                    50
                )
            ) <= 50

        finally:

            transaction.rollback()
