import os

from contextlib import contextmanager
from uuid import uuid4

import pytest

from sqlalchemy import text

from app.db.app_connection import get_app_engine

from app.security.password_security import (
    hash_password,
    verify_password
)

from app.security.session_security import (
    generate_session_token,
    hash_session_token
)

from app.security.otp_security import hash_otp

from app.security.otp_key import get_otp_secret_key

from app.repositories.verification_repository import (
    create_verification_challenge
)

from app.repositories.session_repository import (
    create_session,
    get_session_user
)

from app.services import password_reset_service


@pytest.mark.skipif(
    os.getenv("QUERYMIND_RUN_DB_TESTS") != "1",
    reason="Database integration opt-in required."
)
@pytest.mark.parametrize("verified", [True, False])
def test_real_password_recovery(monkeypatch, verified):

    old_password = "QueryMind-Old-Test-Password"
    new_password = "QueryMind-New-Test-Password"

    email = f"recovery-{uuid4().hex}@example.com"

    old_hash = hash_password(old_password)

    otp = "123456"

    challenge_id = uuid4()

    with get_app_engine().connect() as connection:

        transaction = connection.begin()

        try:

            user_id = connection.execute(
                text("""
                    INSERT INTO app_data.users (
                        full_name,
                        email,
                        password_hash,
                        email_verified_at
                    )
                    VALUES (
                        'Recovery Integration Test',
                        :email,
                        :password_hash,
                        CASE WHEN :verified
                            THEN NOW()
                            ELSE NULL
                        END
                    )
                    RETURNING id
                """),
                {
                    "email": email,
                    "password_hash": old_hash,
                    "verified": verified
                }
            ).scalar_one()

            token_hash = hash_session_token(
                generate_session_token()
            )

            if verified:

                assert create_session(
                    connection,
                    user_id,
                    token_hash,
                    old_hash,
                    3600
                ) is not None

                assert get_session_user(
                    connection,
                    token_hash
                ) is not None

            digest = hash_otp(
                otp,
                challenge_id,
                "password_reset",
                get_otp_secret_key()
            )

            assert create_verification_challenge(
                connection,
                challenge_id,
                user_id,
                "password_reset",
                digest
            ) == challenge_id

            class TransactionEngine:

                @contextmanager
                def begin(self):

                    with connection.begin_nested():

                        yield connection

            monkeypatch.setattr(
                password_reset_service,
                "get_app_engine",
                lambda: TransactionEngine()
            )

            assert not (
                password_reset_service.complete_password_reset(
                    email,
                    "654321",
                    new_password
                )
            )

            assert password_reset_service.complete_password_reset(
                email,
                otp,
                new_password
            )

            account = connection.execute(
                text("""
                    SELECT
                        password_hash,
                        email_verified_at
                    FROM app_data.users
                    WHERE id = :user_id
                """),
                {"user_id": user_id}
            ).mappings().one()

            assert verify_password(
                new_password,
                account["password_hash"]
            )

            assert not verify_password(
                old_password,
                account["password_hash"]
            )

            assert account["email_verified_at"] is not None

            assert get_session_user(
                connection,
                token_hash
            ) is None

            assert not (
                password_reset_service.complete_password_reset(
                    email,
                    otp,
                    old_password
                )
            )

        finally:

            transaction.rollback()
