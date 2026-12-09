from datetime import datetime, timezone
from unittest.mock import Mock, MagicMock
from uuid import uuid4

import pytest

from sqlalchemy.exc import SQLAlchemyError

from app.schemas.auth import (
    RegisterRequest,
    UserProfile
)

from app.services import auth_service


@pytest.fixture
def registration_context(monkeypatch):

    request = RegisterRequest(

        name="Test User",

        email="user@example.com",

        password="QueryMind-Test-Password-2026"

    )

    profile = UserProfile(

        id=uuid4(),

        name="Test User",

        email="user@example.com",

        created_at=datetime.now(timezone.utc)

    )

    engine = MagicMock()

    connection = (
        engine.begin.return_value
        .__enter__.return_value
    )

    mock_get_engine = Mock(
        return_value=engine
    )

    mock_hash = Mock(
        return_value="test-encoded-hash"
    )

    mock_create_user = Mock(
        return_value=profile
    )

    monkeypatch.setattr(
        auth_service,
        "get_app_engine",
        mock_get_engine
    )

    monkeypatch.setattr(
        auth_service,
        "hash_password",
        mock_hash
    )

    monkeypatch.setattr(
        auth_service,
        "create_user",
        mock_create_user
    )

    return {

        "request": request,

        "profile": profile,

        "engine": engine,

        "connection": connection,

        "get_engine": mock_get_engine,

        "hash_password": mock_hash,

        "create_user": mock_create_user

    }


# TEST 1 — SUCCESSFUL REGISTRATION

def test_successful_registration(
    registration_context
):

    context = registration_context

    result = auth_service.register_user(
        context["request"]
    )

    assert result == context["profile"]

    context["hash_password"].assert_called_once_with(
        "QueryMind-Test-Password-2026"
    )

    context["create_user"].assert_called_once_with(

        connection=context["connection"],

        name="Test User",

        email="user@example.com",

        password_hash="test-encoded-hash"

    )

    context["engine"].begin.assert_called_once()

    (
        context["engine"]
        .begin.return_value
        .__exit__.assert_called_once_with(
            None,
            None,
            None
        )
    )

    assert "password_hash" not in result.model_dump()


# TEST 2 — DUPLICATE REGISTRATION

def test_duplicate_registration(
    registration_context
):

    context = registration_context

    context["create_user"].return_value = None

    with pytest.raises(
        auth_service.DuplicateUserError
    ):

        auth_service.register_user(
            context["request"]
        )

    context["create_user"].assert_called_once()

    context["engine"].begin.return_value \
        .__exit__.assert_called_once()


# TESTS 3-4 — DATABASE AND CONFIGURATION FAILURE

@pytest.mark.parametrize(
    "database_error",
    [
        SQLAlchemyError(
            "Sensitive database information"
        ),

        RuntimeError(
            "Sensitive configuration information"
        )
    ]
)
def test_database_failure(
    registration_context,
    database_error
):

    context = registration_context

    context["get_engine"].side_effect = (
        database_error
    )

    with pytest.raises(
        auth_service.RegistrationUnavailableError
    ) as error:

        auth_service.register_user(
            context["request"]
        )

    assert str(error.value) == (
        "Registration is currently unavailable."
    )

    assert "Sensitive" not in str(error.value)

    context["create_user"].assert_not_called()


# TEST 5 — TRANSACTION COMMIT FAILURE

def test_commit_failure(
    registration_context
):

    context = registration_context

    context["engine"].begin.return_value \
        .__exit__.side_effect = SQLAlchemyError(
            "Commit failed"
    )

    with pytest.raises(
        auth_service.RegistrationUnavailableError
    ):

        auth_service.register_user(
            context["request"]
        )

    context["create_user"].assert_called_once()
