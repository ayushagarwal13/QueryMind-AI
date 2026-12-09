from datetime import datetime, timezone, timedelta
from unittest.mock import Mock
from uuid import uuid4

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings

from app.api.routes.auth import router

from app.api.auth_dependencies import (
    SESSION_COOKIE_NAME
)

from app.schemas.auth import UserProfile

from app.services import session_service

from app.security.session_security import (
    generate_session_token
)


LOGIN_URL = "/api/v1/auth/login"

ME_URL = "/api/v1/auth/me"

LOGOUT_URL = "/api/v1/auth/logout"

TRUSTED_ORIGIN = "http://127.0.0.1:5173"

TEST_PASSWORD = "QueryMind-Test-Password-2026"


def login_payload():

    return {
        "email": "user@example.com",
        "password": TEST_PASSWORD
    }


def trusted_headers():

    return {
        "Origin": TRUSTED_ORIGIN
    }


@pytest.fixture
def session_api(monkeypatch):

    monkeypatch.setattr(
        settings,
        "AUTH_COOKIE_SECURE",
        False
    )

    monkeypatch.setattr(
        settings,
        "AUTH_ALLOWED_ORIGINS",
        [
            TRUSTED_ORIGIN,
            "http://127.0.0.1:8000"
        ]
    )

    profile = UserProfile(
        id=uuid4(),
        name="Test User",
        email="user@example.com",
        created_at=datetime.now(timezone.utc)
    )

    token = generate_session_token()

    login_result = session_service.LoginResult(
        profile=profile,
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(days=7)
        ),
        session_token=token
    )

    mock_login = Mock(
        return_value=login_result
    )

    mock_authenticate = Mock(
        return_value=profile
    )

    mock_logout = Mock(
        return_value=True
    )

    monkeypatch.setattr(
        session_service,
        "login_user",
        mock_login
    )

    monkeypatch.setattr(
        session_service,
        "authenticate_session",
        mock_authenticate
    )

    monkeypatch.setattr(
        session_service,
        "logout_user",
        mock_logout
    )

    app = FastAPI()

    app.include_router(router)

    with TestClient(
        app,
        base_url="http://127.0.0.1:8000"
    ) as client:

        yield {
            "client": client,
            "profile": profile,
            "token": token,
            "login": mock_login,
            "authenticate": mock_authenticate,
            "logout": mock_logout
        }


# TEST 1 — SUCCESSFUL LOGIN

def test_successful_login(session_api):

    context = session_api

    response = context["client"].post(
        LOGIN_URL,
        json=login_payload(),
        headers=trusted_headers()
    )

    assert response.status_code == 200

    assert response.json() == (
        context["profile"].model_dump(mode="json")
    )

    cookie = response.headers["set-cookie"]

    assert "HttpOnly" in cookie

    assert "SameSite=lax" in cookie

    assert "Max-Age=604800" in cookie

    assert "Path=/" in cookie

    assert "; secure" not in cookie.lower()

    assert context["client"].cookies.get(
        SESSION_COOKIE_NAME
    ) == context["token"]

    assert context["token"] not in response.text

    assert TEST_PASSWORD not in response.text

    assert response.headers["cache-control"] == (
        "no-store"
    )

    context["login"].assert_called_once()


# TEST 2 — SECURE PRODUCTION COOKIE

def test_secure_cookie(
    session_api,
    monkeypatch
):

    monkeypatch.setattr(
        settings,
        "AUTH_COOKIE_SECURE",
        True
    )

    response = session_api["client"].post(
        LOGIN_URL,
        json=login_payload(),
        headers=trusted_headers()
    )

    assert response.status_code == 200

    assert "; secure" in (
        response.headers["set-cookie"].lower()
    )


# TEST 3 — INVALID CREDENTIALS

def test_invalid_credentials(session_api):

    session_api["login"].side_effect = (
        session_service.InvalidCredentialsError()
    )

    response = session_api["client"].post(
        LOGIN_URL,
        json=login_payload(),
        headers=trusted_headers()
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Invalid email or password."
    }

    assert "set-cookie" not in response.headers

    assert response.headers["cache-control"] == (
        "no-store"
    )


# TEST 4 — LOGIN DATABASE UNAVAILABLE

def test_login_database_unavailable(session_api):

    session_api["login"].side_effect = (
        session_service.SessionUnavailableError(
            "Sensitive database information"
        )
    )

    response = session_api["client"].post(
        LOGIN_URL,
        json=login_payload(),
        headers=trusted_headers()
    )

    assert response.status_code == 503

    assert response.json() == {
        "detail": (
            "Authentication is currently unavailable."
        )
    }

    assert "Sensitive" not in response.text

    assert "set-cookie" not in response.headers


# TEST 5 — UNEXPECTED LOGIN FAILURE

def test_unexpected_login_failure(session_api):

    session_api["login"].side_effect = RuntimeError(
        "Private internal information"
    )

    response = session_api["client"].post(
        LOGIN_URL,
        json=login_payload(),
        headers=trusted_headers()
    )

    assert response.status_code == 500

    assert "Private" not in response.text

    assert "set-cookie" not in response.headers


# TEST 6 — SANITIZED LOGIN VALIDATION

def test_invalid_login_payload(session_api):

    response = session_api["client"].post(
        LOGIN_URL,
        json={
            "email": "invalid-email",
            "password": TEST_PASSWORD
        },
        headers=trusted_headers()
    )

    assert response.status_code == 422

    assert TEST_PASSWORD not in response.text

    session_api["login"].assert_not_called()


# TESTS 7-14 — ORIGIN PROTECTION

@pytest.mark.parametrize(
    "endpoint",
    [
        LOGIN_URL,
        LOGOUT_URL
    ]
)
@pytest.mark.parametrize(
    "origin",
    [
        None,
        "null",
        "https://evil.example",
        "http://127.0.0.1:5174"
    ]
)
def test_untrusted_origin(
    session_api,
    endpoint,
    origin
):

    headers = (
        {"Origin": origin}
        if origin is not None
        else {}
    )

    response = session_api["client"].post(
        endpoint,
        json=login_payload(),
        headers=headers
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Untrusted request origin."
    }

    session_api["login"].assert_not_called()

    session_api["logout"].assert_not_called()


# TEST 15 — AUTHENTICATED PROFILE

def test_authenticated_profile(session_api):

    client = session_api["client"]

    client.post(
        LOGIN_URL,
        json=login_payload(),
        headers=trusted_headers()
    )

    response = client.get(ME_URL)

    assert response.status_code == 200

    assert response.json() == (
        session_api["profile"].model_dump(
            mode="json"
        )
    )

    session_api["authenticate"].assert_called_once_with(
        session_api["token"]
    )

    assert response.headers["cache-control"] == (
        "no-store"
    )


# TEST 16 — MISSING SESSION COOKIE

def test_missing_session_cookie(session_api):

    response = session_api["client"].get(
        ME_URL
    )

    assert response.status_code == 401

    session_api["authenticate"].assert_not_called()


# TEST 17 — INVALID OR EXPIRED SESSION

def test_invalid_session(session_api):

    client = session_api["client"]

    client.cookies.set(
        SESSION_COOKIE_NAME,
        session_api["token"]
    )

    session_api["authenticate"].return_value = None

    response = client.get(ME_URL)

    assert response.status_code == 401


# TEST 18 — SESSION DATABASE UNAVAILABLE

def test_profile_database_unavailable(session_api):

    client = session_api["client"]

    client.cookies.set(
        SESSION_COOKIE_NAME,
        session_api["token"]
    )

    session_api["authenticate"].side_effect = (
        session_service.SessionUnavailableError()
    )

    response = client.get(ME_URL)

    assert response.status_code == 503


# TEST 19 — SUCCESSFUL LOGOUT

def test_successful_logout(session_api):

    client = session_api["client"]

    client.post(
        LOGIN_URL,
        json=login_payload(),
        headers=trusted_headers()
    )

    response = client.post(
        LOGOUT_URL,
        headers=trusted_headers()
    )

    assert response.status_code == 204

    assert response.content == b""

    assert "Max-Age=0" in (
        response.headers["set-cookie"]
    )

    assert client.cookies.get(
        SESSION_COOKIE_NAME
    ) is None

    session_api["logout"].assert_called_once_with(
        session_api["token"]
    )

    assert client.get(ME_URL).status_code == 401


# TEST 20 — LOGOUT WITHOUT COOKIE

def test_logout_without_cookie(session_api):

    response = session_api["client"].post(
        LOGOUT_URL,
        headers=trusted_headers()
    )

    assert response.status_code == 204

    session_api["logout"].assert_not_called()


# TEST 21 — LOGOUT DATABASE FAILURE

def test_logout_database_unavailable(session_api):

    client = session_api["client"]

    client.post(
        LOGIN_URL,
        json=login_payload(),
        headers=trusted_headers()
    )

    session_api["logout"].side_effect = (
        session_service.SessionUnavailableError()
    )

    response = client.post(
        LOGOUT_URL,
        headers=trusted_headers()
    )

    assert response.status_code == 503

    assert client.cookies.get(
        SESSION_COOKIE_NAME
    ) == session_api["token"]


# TEST 22 — MAIN APPLICATION ROUTES

def test_session_routes_registered():

    from app.main import app

    paths = app.openapi()["paths"]

    assert "post" in paths[LOGIN_URL]

    assert "get" in paths[ME_URL]

    assert "post" in paths[LOGOUT_URL]


@pytest.fixture(autouse=True)
def isolate_auth_rate_limits(monkeypatch):

    from app.api.routes import auth as auth_routes

    monkeypatch.setattr(
        auth_routes,
        "apply_auth_limits",
        lambda *args, **kwargs: None
    )
