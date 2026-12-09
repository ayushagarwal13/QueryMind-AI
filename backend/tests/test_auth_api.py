from datetime import datetime, timezone
from unittest.mock import Mock
from uuid import uuid4

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes.auth import router

from app.schemas.auth import UserProfile

from app.services import auth_service


REGISTER_URL = "/api/v1/auth/register"

TEST_PASSWORD = "QueryMind-Test-Password-2026"


@pytest.fixture
def registration_api(monkeypatch):

    profile = UserProfile(

        id=uuid4(),

        name="Test User",

        email="user@example.com",

        created_at=datetime.now(timezone.utc)

    )

    mock_register = Mock(
        return_value=profile
    )

    monkeypatch.setattr(

        auth_service,

        "register_user",

        mock_register

    )

    app = FastAPI()

    app.include_router(router)

    with TestClient(app, headers={"Origin": "http://127.0.0.1:5173"}) as client:

        yield client, mock_register, profile


def valid_payload():

    return {

        "name": "Test User",

        "email": "user@example.com",

        "password": TEST_PASSWORD

    }


# TEST 1 — SUCCESSFUL REGISTRATION

def test_registration_success(
    registration_api
):

    client, mock_register, profile = registration_api

    response = client.post(

        REGISTER_URL,

        json=valid_payload()

    )

    assert response.status_code == 201

    assert response.json() == (
        profile.model_dump(mode="json")
    )

    assert TEST_PASSWORD not in response.text

    assert "password_hash" not in response.json()

    mock_register.assert_called_once()


# TEST 2 — DUPLICATE EMAIL

def test_duplicate_email(
    registration_api
):

    client, mock_register, _ = registration_api

    mock_register.side_effect = (
        auth_service.DuplicateUserError()
    )

    response = client.post(

        REGISTER_URL,

        json=valid_payload()

    )

    assert response.status_code == 409

    assert response.json() == {

        "detail": (
            "An account with this email already exists."
        )

    }


# TEST 3 — DATABASE UNAVAILABLE

def test_registration_unavailable(
    registration_api
):

    client, mock_register, _ = registration_api

    mock_register.side_effect = (
        auth_service.RegistrationUnavailableError(
            "Private database information"
        )
    )

    response = client.post(

        REGISTER_URL,

        json=valid_payload()

    )

    assert response.status_code == 503

    assert response.json() == {

        "detail": (
            "Registration is currently unavailable."
        )

    }

    assert "Private" not in response.text


# TEST 4 — UNEXPECTED INTERNAL ERROR

def test_unexpected_registration_error(
    registration_api
):

    client, mock_register, _ = registration_api

    mock_register.side_effect = RuntimeError(
        "Sensitive internal information"
    )

    response = client.post(

        REGISTER_URL,

        json=valid_payload()

    )

    assert response.status_code == 500

    assert response.json() == {

        "detail": "Unable to complete registration."

    }

    assert "Sensitive" not in response.text


# TESTS 5-9 — SANITIZED VALIDATION ERRORS

@pytest.mark.parametrize(
    "changes",
    [
        {"password": "short-secret"},

        {"email": "invalid-email"},

        {"name": None},

        {"is_admin": True},

        {"password": 123456789}
    ]
)
def test_registration_validation_errors(
    registration_api,
    changes
):

    client, mock_register, _ = registration_api

    payload = valid_payload()

    payload.update(changes)

    response = client.post(

        REGISTER_URL,

        json=payload

    )

    assert response.status_code == 422

    assert response.json() == {

        "detail": (
            "Invalid authentication request. "
            "Please check your input."
        )

    }

    assert TEST_PASSWORD not in response.text

    assert "short-secret" not in response.text

    assert "123456789" not in response.text

    mock_register.assert_not_called()


# TEST 10 — MALFORMED JSON REQUEST

def test_malformed_registration_json(
    registration_api
):

    client, mock_register, _ = registration_api

    response = client.post(

        REGISTER_URL,

        content='{"password": "private-secret",',

        headers={
            "Content-Type": "application/json"
        }

    )

    assert response.status_code == 422

    assert "private-secret" not in response.text

    mock_register.assert_not_called()


# TEST 11 — MAIN APPLICATION ROUTER

def test_registration_route_registered():

    from app.main import app

    paths = app.openapi()["paths"]

    assert REGISTER_URL in paths

    assert "post" in paths[REGISTER_URL]


@pytest.fixture(autouse=True)
def isolate_auth_rate_limits(monkeypatch):

    from app.api.routes import auth as auth_routes

    monkeypatch.setattr(
        auth_routes,
        "apply_auth_limits",
        lambda *args, **kwargs: None
    )
