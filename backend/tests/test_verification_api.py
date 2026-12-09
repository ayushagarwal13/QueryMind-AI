from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings

from app.api.routes import verification as api


ORIGIN = "http://127.0.0.1:5173"

REQUEST_URL = "/api/v1/auth/request-verification"

VERIFY_URL = "/api/v1/auth/verify-email"


@pytest.fixture
def context(monkeypatch):

    monkeypatch.setattr(
        settings,
        "AUTH_ALLOWED_ORIGINS",
        [ORIGIN]
    )

    user_id = uuid4()

    challenge_id = uuid4()

    credentials = Mock(return_value=user_id)

    rate_limit = Mock()

    issue = Mock(
        return_value=SimpleNamespace(
            challenge_id=challenge_id,
            email="test@example.com",
            otp="123456"
        )
    )

    send = Mock(return_value="message-id")

    verify = Mock(return_value=True)

    monkeypatch.setattr(
        api.verification_credentials_service,
        "require_verification_credentials",
        credentials
    )

    monkeypatch.setattr(
        api.rate_limit_service,
        "enforce_rate_limit",
        rate_limit
    )

    monkeypatch.setattr(
        api.email_verification_service,
        "issue_email_verification",
        issue
    )

    monkeypatch.setattr(
        api.email_service,
        "send_verification_email",
        send
    )

    monkeypatch.setattr(
        api.email_verification_service,
        "verify_email",
        verify
    )

    app = FastAPI()

    app.include_router(api.router)

    request_payload = {
        "email": "test@example.com",
        "password": "Temporary-Test-Password"
    }

    verify_payload = {
        **request_payload,
        "challenge_id": str(challenge_id),
        "otp": "123456"
    }

    with TestClient(
        app,
        headers={"Origin": ORIGIN}
    ) as client:

        yield SimpleNamespace(
            client=client,
            user_id=user_id,
            challenge_id=challenge_id,
            credentials=credentials,
            rate_limit=rate_limit,
            issue=issue,
            send=send,
            verify=verify,
            request_payload=request_payload,
            verify_payload=verify_payload
        )


def test_request_verification(context):

    response = context.client.post(
        REQUEST_URL,
        json=context.request_payload
    )

    assert response.status_code == 200

    data = response.json()

    assert data["challenge_id"] == str(
        context.challenge_id
    )

    assert data["valid_for_seconds"] == 600

    assert data["resend_cooldown_seconds"] == 60

    assert "otp" not in data

    assert "123456" not in response.text

    assert context.rate_limit.call_count == 3

    context.send.assert_called_once_with(
        recipient="test@example.com",
        otp="123456",
        challenge_id=context.challenge_id
    )


def test_verify_email(context):

    response = context.client.post(
        VERIFY_URL,
        json=context.verify_payload
    )

    assert response.status_code == 200

    assert response.json()["verified"] is True

    context.verify.assert_called_once_with(
        user_id=context.user_id,
        challenge_id=context.challenge_id,
        otp="123456"
    )

    assert context.rate_limit.call_count == 2


def test_incorrect_otp(context):

    context.verify.return_value = False

    response = context.client.post(
        VERIFY_URL,
        json=context.verify_payload
    )

    assert response.status_code == 400


def test_resend_cooldown(context):

    context.issue.side_effect = (
        api.email_verification_service
        .VerificationCooldownError()
    )

    response = context.client.post(
        REQUEST_URL,
        json=context.request_payload
    )

    assert response.status_code == 429

    context.send.assert_not_called()


def test_ineligible_account(context):

    context.issue.side_effect = (
        api.email_verification_service
        .VerificationNotEligibleError()
    )

    response = context.client.post(
        REQUEST_URL,
        json=context.request_payload
    )

    assert response.status_code == 409

    context.send.assert_not_called()


def test_email_delivery_failure(context):

    context.send.side_effect = (
        api.email_service.EmailDeliveryError(
            "Private provider details"
        )
    )

    response = context.client.post(
        REQUEST_URL,
        json=context.request_payload
    )

    assert response.status_code == 503

    assert "Private provider details" not in response.text


@pytest.mark.parametrize(
    "endpoint",
    [REQUEST_URL, VERIFY_URL]
)
def test_invalid_credentials(context, endpoint):

    context.credentials.side_effect = (
        api.verification_credentials_service
        .InvalidVerificationCredentialsError()
    )

    payload = (
        context.request_payload
        if endpoint == REQUEST_URL
        else context.verify_payload
    )

    response = context.client.post(
        endpoint,
        json=payload
    )

    assert response.status_code == 401

    context.issue.assert_not_called()

    context.send.assert_not_called()

    context.verify.assert_not_called()


@pytest.mark.parametrize(
    "error_class,status",
    [
        (
            api.rate_limit_service.RateLimitExceededError,
            429
        ),
        (
            api.rate_limit_service.RateLimitUnavailableError,
            503
        )
    ]
)
def test_rate_limit(context, error_class, status):

    context.rate_limit.side_effect = error_class()

    response = context.client.post(
        REQUEST_URL,
        json=context.request_payload
    )

    assert response.status_code == status

    context.credentials.assert_not_called()

    context.send.assert_not_called()


@pytest.mark.parametrize(
    "endpoint",
    [REQUEST_URL, VERIFY_URL]
)
@pytest.mark.parametrize(
    "origin",
    [None, "https://untrusted.example"]
)
def test_untrusted_origin(context, endpoint, origin):

    if origin is None:

        context.client.headers.pop("Origin", None)

    else:

        context.client.headers["Origin"] = origin

    payload = (
        context.request_payload
        if endpoint == REQUEST_URL
        else context.verify_payload
    )

    response = context.client.post(
        endpoint,
        json=payload
    )

    assert response.status_code == 403

    context.credentials.assert_not_called()

    context.send.assert_not_called()

    context.verify.assert_not_called()


def test_invalid_otp_format(context):

    payload = {
        **context.verify_payload,
        "otp": "invalid"
    }

    response = context.client.post(
        VERIFY_URL,
        json=payload
    )

    assert response.status_code == 422

    context.verify.assert_not_called()


@pytest.mark.parametrize(
    "endpoint",
    [REQUEST_URL, VERIFY_URL]
)
def test_verification_service_unavailable(
    context,
    endpoint
):

    error = (
        api.email_verification_service
        .VerificationUnavailableError()
    )

    context.issue.side_effect = error

    context.verify.side_effect = error

    payload = (
        context.request_payload
        if endpoint == REQUEST_URL
        else context.verify_payload
    )

    response = context.client.post(
        endpoint,
        json=payload
    )

    assert response.status_code == 503
