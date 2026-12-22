from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings

from app.api.routes import (
    auth as auth_api,
    password_reset as reset_api
)

from app.services import (
    rate_limit_service,
    password_reset_service
)


ORIGIN = "http://127.0.0.1:5173"

BASE = "/api/v1/auth"

EMAIL = "test@example.com"

PASSWORD = "QueryMind-Test-Password-2026"


PAYLOADS = {

    "register": {
        "name": "Test User",
        "email": EMAIL,
        "password": PASSWORD
    },

    "login": {
        "email": EMAIL,
        "password": PASSWORD
    },

    "forgot-password": {
        "email": EMAIL
    },

    "reset-password": {
        "email": EMAIL,
        "otp": "123456",
        "new_password": PASSWORD
    }

}


@pytest.fixture
def context(monkeypatch):

    monkeypatch.setattr(
        settings,
        "AUTH_ALLOWED_ORIGINS",
        [ORIGIN]
    )

    limit = Mock()

    request_reset = Mock()

    complete_reset = Mock(return_value=True)

    login = Mock()

    register = Mock()

    monkeypatch.setattr(
        rate_limit_service,
        "enforce_rate_limit",
        limit
    )

    monkeypatch.setattr(
        password_reset_service,
        "request_password_reset",
        request_reset
    )

    monkeypatch.setattr(
        password_reset_service,
        "complete_password_reset",
        complete_reset
    )

    monkeypatch.setattr(
        auth_api.session_service,
        "login_user",
        login
    )

    monkeypatch.setattr(
        auth_api.auth_service,
        "register_user",
        register
    )

    app = FastAPI()

    app.include_router(auth_api.router)

    app.include_router(reset_api.router)

    with TestClient(app) as client:

        yield SimpleNamespace(
            client=client,
            limit=limit,
            request_reset=request_reset,
            complete_reset=complete_reset,
            login=login,
            register=register
        )


def post(context, endpoint, payload=None):

    return context.client.post(
        f"{BASE}/{endpoint}",
        headers={"Origin": ORIGIN},
        json=(
            PAYLOADS[endpoint]
            if payload is None
            else payload
        )
    )


def test_generic_recovery_response(context):

    response = post(context, "forgot-password")

    assert response.status_code == 202

    assert "If an eligible account exists" in (
        response.json()["message"]
    )

    assert "otp" not in response.json()

    context.request_reset.assert_called_once_with(EMAIL)


def test_successful_password_reset(context):

    response = post(context, "reset-password")

    assert response.status_code == 200

    assert "set-cookie" not in response.headers

    context.complete_reset.assert_called_once_with(
        email=EMAIL,
        otp="123456",
        new_password=PASSWORD
    )


def test_invalid_recovery_code(context):

    context.complete_reset.return_value = False

    response = post(context, "reset-password")

    assert response.status_code == 400


def test_malformed_recovery_code(context):

    payload = {
        **PAYLOADS["reset-password"],
        "otp": "invalid"
    }

    response = post(
        context,
        "reset-password",
        payload
    )

    assert response.status_code == 422

    context.complete_reset.assert_not_called()


@pytest.mark.parametrize(
    "endpoint",
    list(PAYLOADS)
)
def test_missing_origin(context, endpoint):

    response = context.client.post(
        f"{BASE}/{endpoint}",
        json=PAYLOADS[endpoint]
    )

    assert response.status_code == 403

    context.limit.assert_not_called()


@pytest.mark.parametrize(
    "endpoint",
    list(PAYLOADS)
)
def test_rate_limit_enforced(context, endpoint):

    context.limit.side_effect = (
        rate_limit_service.RateLimitExceededError()
    )

    response = post(context, endpoint)

    assert response.status_code == 429

    context.request_reset.assert_not_called()

    context.complete_reset.assert_not_called()

    context.login.assert_not_called()

    context.register.assert_not_called()


def test_rate_limit_unavailable(context):

    context.limit.side_effect = (
        rate_limit_service.RateLimitUnavailableError()
    )

    response = post(context, "login")

    assert response.status_code == 503

    context.login.assert_not_called()


def test_recovery_rate_limit_policy(context):

    response = post(context, "forgot-password")

    assert response.status_code == 202

    calls = context.limit.call_args_list

    assert len(calls) == 2

    assert calls[0].kwargs["scope"] == "reset_request_ip"

    assert calls[1].kwargs == {
        "scope": "reset_request_email",
        "subject": EMAIL,
        "max_requests": 3,
        "window_seconds": 3600
    }


@pytest.mark.parametrize(
    "endpoint,field",
    [
        ("register", "password"),
        ("reset-password", "new_password")
    ]
)
def test_weak_password_rejected(context, endpoint, field):

    payload = {
        **PAYLOADS[endpoint],
        field: "QueryMind-Test-Password"
    }

    response = post(context, endpoint, payload)

    assert response.status_code == 422

    context.register.assert_not_called()
    context.complete_reset.assert_not_called()
