from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, MagicMock
from uuid import uuid4

import pytest

from sqlalchemy.exc import SQLAlchemyError

from app.schemas.auth import (
    LoginRequest,
    UserProfile
)

from app.repositories.user_repository import (
    UserRecord
)

from app.services import session_service

from app.security.session_security import (
    generate_session_token,
    hash_session_token
)


TEST_PASSWORD = "QueryMind-Test-Password-2026"


@pytest.fixture
def session_context(monkeypatch):

    profile = UserProfile(
        id=uuid4(),
        name="Test User",
        email="user@example.com",
        created_at=datetime.now(timezone.utc)
    )

    user = UserRecord(
        profile=profile,
        is_active=True,
        password_hash="test-password-hash",
        email_verified_at=datetime.now(timezone.utc)
    )

    request = LoginRequest(
        email="user@example.com",
        password=TEST_PASSWORD
    )

    engine = MagicMock()

    read_connection = (
        engine.connect.return_value
        .__enter__.return_value
    )

    write_connection = (
        engine.begin.return_value
        .__enter__.return_value
    )

    token = generate_session_token()

    token_hash = hash_session_token(token)

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(days=7)
    )

    mocks = {

        "get_app_engine": Mock(
            return_value=engine
        ),

        "get_user_by_email": Mock(
            return_value=user
        ),

        "verify_password": Mock(
            return_value=True
        ),

        "generate_session_token": Mock(
            return_value=token
        ),

        "create_session": Mock(
            return_value=expires_at
        ),

        "get_session_user": Mock(
            return_value=profile
        ),

        "revoke_session": Mock(
            return_value=True
        )
    }

    for name, mock in mocks.items():

        monkeypatch.setattr(
            session_service,
            name,
            mock
        )

    return {
        "profile": profile,
        "user": user,
        "request": request,
        "engine": engine,
        "read_connection": read_connection,
        "write_connection": write_connection,
        "token": token,
        "token_hash": token_hash,
        "expires_at": expires_at,
        **mocks
    }


# TEST 1 — SUCCESSFUL LOGIN

def test_successful_login(session_context):

    context = session_context

    result = session_service.login_user(
        context["request"]
    )

    assert result.profile == context["profile"]

    assert result.session_token == context["token"]

    assert result.expires_at == context["expires_at"]

    context["verify_password"].assert_called_once_with(
        TEST_PASSWORD,
        "test-password-hash"
    )

    context["create_session"].assert_called_once_with(
        connection=context["write_connection"],
        user_id=context["profile"].id,
        token_hash=context["token_hash"],
        expected_password_hash="test-password-hash",
        ttl_seconds=604800
    )

    assert context["token"] not in repr(result)

    context["engine"].begin.return_value \
        .__exit__.assert_called_once_with(
            None,
            None,
            None
    )


# TESTS 2-4 — INVALID LOGIN ATTEMPTS

@pytest.mark.parametrize(
    "scenario",
    [
        "unknown_user",
        "incorrect_password",
        "inactive_user"
    ]
)
def test_invalid_login(
    session_context,
    scenario
):

    context = session_context

    if scenario == "unknown_user":

        context["get_user_by_email"].return_value = None

    elif scenario == "incorrect_password":

        context["verify_password"].return_value = False

    elif scenario == "inactive_user":

        context["get_user_by_email"].return_value = (
            UserRecord(
                profile=context["profile"],
                is_active=False,
                password_hash="test-password-hash",
                email_verified_at=datetime.now(
                    timezone.utc
                )
            )
        )

    with pytest.raises(
        session_service.InvalidCredentialsError,
        match="Invalid email or password"
    ):

        session_service.login_user(
            context["request"]
        )

    context["create_session"].assert_not_called()

    context["generate_session_token"].assert_not_called()

    expected_hash = (
        session_service.DUMMY_PASSWORD_HASH
        if scenario == "unknown_user"
        else "test-password-hash"
    )

    context["verify_password"].assert_called_once_with(
        TEST_PASSWORD,
        expected_hash
    )


# TEST 5 — USER CHANGED BEFORE SESSION CREATION

def test_session_creation_rejected(session_context):

    context = session_context

    context["create_session"].return_value = None

    with pytest.raises(
        session_service.InvalidCredentialsError
    ):

        session_service.login_user(
            context["request"]
        )


# TEST 6 — DATABASE FAILURE

def test_login_database_failure(session_context):

    context = session_context

    context["get_app_engine"].side_effect = (
        SQLAlchemyError(
            "Sensitive database information"
        )
    )

    with pytest.raises(
        session_service.SessionUnavailableError
    ) as error:

        session_service.login_user(
            context["request"]
        )

    assert str(error.value) == (
        "Authentication is currently unavailable."
    )

    assert "Sensitive" not in str(error.value)


# TEST 7 — SESSION COMMIT FAILURE

def test_session_commit_failure(session_context):

    context = session_context

    context["engine"].begin.return_value \
        .__exit__.side_effect = SQLAlchemyError(
            "Commit failed"
    )

    with pytest.raises(
        session_service.SessionUnavailableError
    ):

        session_service.login_user(
            context["request"]
        )


# TEST 8 — VALID SESSION AUTHENTICATION

def test_authenticate_session(session_context):

    context = session_context

    result = session_service.authenticate_session(
        context["token"]
    )

    assert result == context["profile"]

    context["get_session_user"].assert_called_once_with(
        context["read_connection"],
        context["token_hash"]
    )


# TEST 9 — MALFORMED SESSION TOKEN

def test_invalid_session_token(session_context):

    context = session_context

    result = session_service.authenticate_session(
        "invalid-token"
    )

    assert result is None

    context["get_app_engine"].assert_not_called()


# TEST 10 — SESSION NOT FOUND

def test_missing_session(session_context):

    context = session_context

    context["get_session_user"].return_value = None

    assert session_service.authenticate_session(
        context["token"]
    ) is None


# TEST 11 — SUCCESSFUL LOGOUT

def test_successful_logout(session_context):

    context = session_context

    result = session_service.logout_user(
        context["token"]
    )

    assert result is True

    context["revoke_session"].assert_called_once_with(
        context["write_connection"],
        context["token_hash"]
    )


# TEST 12 — INVALID LOGOUT TOKEN

def test_invalid_logout_token(session_context):

    context = session_context

    assert session_service.logout_user(
        "invalid-token"
    ) is False

    context["get_app_engine"].assert_not_called()


# TESTS 13-14 — SESSION DATABASE FAILURES

@pytest.mark.parametrize(
    "operation",
    [
        "authenticate_session",
        "logout_user"
    ]
)
def test_session_database_failure(
    session_context,
    operation
):

    context = session_context

    context["get_app_engine"].side_effect = (
        SQLAlchemyError(
            "Sensitive database information"
        )
    )

    function = getattr(
        session_service,
        operation
    )

    with pytest.raises(
        session_service.SessionUnavailableError
    ) as error:

        function(context["token"])

    assert str(error.value) == (
        "Authentication is currently unavailable."
    )
