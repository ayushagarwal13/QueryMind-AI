from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest

from pydantic import SecretStr

from app.config import settings

from app.services import email_service as service
from app.services import brevo_email_provider as provider


TEST_KEY = "brevo-test-key-not-a-real-secret"
RECIPIENT = "recipient@example.com"
SENDER = "sender@example.com"
OTP = "123456"


def make_response(status, payload):

    return httpx.Response(
        status_code=status,
        json=payload,
        request=httpx.Request(
            "POST",
            provider.BREVO_API_URL
        )
    )


@pytest.fixture
def context(monkeypatch):

    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "brevo")

    monkeypatch.setattr(
        settings,
        "BREVO_API_KEY",
        SecretStr(TEST_KEY)
    )

    monkeypatch.setattr(settings, "BREVO_SENDER_EMAIL", SENDER)
    monkeypatch.setattr(settings, "BREVO_SENDER_NAME", "QueryMind AI")

    post = Mock(
        return_value=make_response(
            201,
            {"messageId": "test-message-id"}
        )
    )

    monkeypatch.setattr(provider.httpx, "post", post)

    return SimpleNamespace(
        post=post,
        challenge_id=uuid4()
    )


@pytest.mark.parametrize(
    "send,subject",
    [
        (
            service.send_verification_email,
            "Verify your QueryMind AI account"
        ),
        (
            service.send_password_reset_email,
            "Reset your QueryMind AI password"
        )
    ]
)
def test_successful_delivery(context, send, subject):

    result = send(
        RECIPIENT,
        OTP,
        context.challenge_id
    )

    assert result == "test-message-id"

    context.post.assert_called_once()

    args, kwargs = context.post.call_args

    assert args[0] == provider.BREVO_API_URL

    assert kwargs["headers"]["api-key"] == TEST_KEY

    assert kwargs["json"]["sender"] == {
        "email": SENDER,
        "name": "QueryMind AI"
    }

    assert kwargs["json"]["to"] == [
        {"email": RECIPIENT}
    ]

    assert kwargs["json"]["subject"] == subject

    assert OTP in kwargs["json"]["textContent"]

    assert kwargs["json"]["htmlContent"]

    assert kwargs["json"]["headers"]["idempotencyKey"] == (
        str(context.challenge_id)
    )

    assert kwargs["follow_redirects"] is False

    assert kwargs["timeout"] == service.EMAIL_TIMEOUT_SECONDS


@pytest.mark.parametrize("status", [400, 401, 429, 503])
def test_provider_error_is_sanitized(context, status, caplog):

    context.post.return_value = make_response(
        status,
        {"message": f"Private provider response: {TEST_KEY} {OTP}"}
    )

    with pytest.raises(service.EmailDeliveryError) as error:

        service.send_verification_email(
            RECIPIENT, OTP, context.challenge_id
        )

    assert TEST_KEY not in str(error.value)
    assert OTP not in str(error.value)

    assert TEST_KEY not in caplog.text
    assert OTP not in caplog.text

    # No automatic fallback or duplicate email request.

    context.post.assert_called_once()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"messageId": ""},
        {"messageId": 123},
        []
    ]
)
def test_invalid_provider_response(context, payload):

    context.post.return_value = make_response(201, payload)

    with pytest.raises(service.EmailDeliveryError):

        service.send_verification_email(
            RECIPIENT, OTP, context.challenge_id
        )


def test_invalid_json_response(context):

    context.post.return_value = httpx.Response(
        201,
        content=b"invalid-json",
        request=httpx.Request("POST", provider.BREVO_API_URL)
    )

    with pytest.raises(service.EmailDeliveryError):

        service.send_verification_email(
            RECIPIENT, OTP, context.challenge_id
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("BREVO_API_KEY", None),
        ("BREVO_API_KEY", SecretStr("")),
        ("BREVO_SENDER_EMAIL", ""),
        ("BREVO_SENDER_NAME", " ")
    ]
)
def test_missing_configuration(context, monkeypatch, field, value):

    monkeypatch.setattr(settings, field, value)

    with pytest.raises(service.EmailDeliveryError):

        service.send_verification_email(
            RECIPIENT, OTP, context.challenge_id
        )

    context.post.assert_not_called()


@pytest.mark.parametrize(
    "field,value",
    [
        ("recipient", "invalid-address"),
        ("otp", "invalid"),
        ("challenge_id", "invalid")
    ]
)
def test_invalid_email_inputs(context, field, value):

    arguments = {
        "recipient": RECIPIENT,
        "otp": OTP,
        "challenge_id": context.challenge_id
    }

    arguments[field] = value

    with pytest.raises(ValueError):

        service.send_verification_email(**arguments)

    context.post.assert_not_called()


def test_invalid_sender(context, monkeypatch):

    monkeypatch.setattr(
        settings,
        "BREVO_SENDER_EMAIL",
        "invalid-sender"
    )

    with pytest.raises(service.EmailDeliveryError):

        service.send_verification_email(
            RECIPIENT, OTP, context.challenge_id
        )

    context.post.assert_not_called()


def test_network_timeout(context):

    context.post.side_effect = httpx.ConnectTimeout(
        "Provider connection timed out"
    )

    with pytest.raises(service.EmailDeliveryError):

        service.send_verification_email(
            RECIPIENT, OTP, context.challenge_id
        )

    context.post.assert_called_once()
