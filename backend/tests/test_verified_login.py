from datetime import datetime, timezone
from unittest.mock import Mock, MagicMock
from uuid import uuid4

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings

from app.api.routes import auth as auth_api

from app.repositories.user_repository import UserRecord

from app.repositories.session_repository import (
    create_session,
    get_session_user
)

from app.schemas.auth import (
    LoginRequest,
    UserProfile
)

from app.services import session_service


@pytest.fixture
def login_context(monkeypatch):

    profile = UserProfile(
        id=uuid4(),
        name="Test User",
        email="test@example.com",
        created_at=datetime.now(timezone.utc)
    )

    user = UserRecord(
        profile=profile,
        is_active=True,
        password_hash="test-hash",
        email_verified_at=None
    )

    engine = MagicMock()

    connection = Mock()

    engine.connect.return_value \
        .__enter__.return_value = connection

    get_user = Mock(return_value=user)

    verify = Mock(return_value=True)

    create = Mock()

    monkeypatch.setattr(
        session_service,
        "get_app_engine",
        lambda: engine
    )

    monkeypatch.setattr(
        session_service,
        "get_user_by_email",
        get_user
    )

    monkeypatch.setattr(
        session_service,
        "verify_password",
        verify
    )

    monkeypatch.setattr(
        session_service,
        "create_session",
        create
    )

    return {
        "verify": verify,
        "create": create,
        "request": LoginRequest(
            email="test@example.com",
            password="Temporary-Test-Password"
        )
    }


def test_unverified_login_rejected(login_context):

    with pytest.raises(
        session_service.EmailVerificationRequiredError
    ):

        session_service.login_user(
            login_context["request"]
        )

    login_context["create"].assert_not_called()


def test_wrong_password_does_not_reveal_verification(
    login_context
):

    login_context["verify"].return_value = False

    with pytest.raises(
        session_service.InvalidCredentialsError
    ):

        session_service.login_user(
            login_context["request"]
        )

    login_context["create"].assert_not_called()


def test_session_creation_requires_verified_email():

    connection = Mock()

    connection.execute.return_value \
        .scalar_one_or_none.return_value = None

    result = create_session(
        connection,
        uuid4(),
        "a" * 64,
        "test-hash",
        604800
    )

    assert result is None

    statement, _ = connection.execute.call_args.args

    assert "email_verified_at IS NOT NULL" in str(
        statement
    )


def test_existing_session_requires_verified_email():

    connection = Mock()

    connection.execute.return_value \
        .mappings.return_value \
        .one_or_none.return_value = None

    assert get_session_user(
        connection,
        "a" * 64
    ) is None

    statement, _ = connection.execute.call_args.args

    assert "u.email_verified_at IS NOT NULL" in str(
        statement
    )


def test_unverified_login_api(monkeypatch):

    origin = "http://127.0.0.1:5173"

    monkeypatch.setattr(
        settings,
        "AUTH_ALLOWED_ORIGINS",
        [origin]
    )

    monkeypatch.setattr(
        session_service,
        "login_user",
        Mock(
            side_effect=(
                session_service
                .EmailVerificationRequiredError()
            )
        )
    )

    app = FastAPI()

    app.include_router(auth_api.router)

    with TestClient(app) as client:

        response = client.post(
            "/api/v1/auth/login",
            headers={"Origin": origin},
            json={
                "email": "test@example.com",
                "password": "Temporary-Test-Password"
            }
        )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Email verification required."
    }

    assert "set-cookie" not in response.headers

    assert response.headers["cache-control"] == "no-store"


@pytest.fixture(autouse=True)
def isolate_auth_rate_limits(monkeypatch):

    from app.api.routes import auth as auth_routes

    monkeypatch.setattr(
        auth_routes,
        "apply_auth_limits",
        lambda *args, **kwargs: None
    )
