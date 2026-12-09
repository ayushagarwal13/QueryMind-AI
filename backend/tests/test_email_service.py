from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest

from pydantic import SecretStr

from app.services import email_service as service

from app.templates.email_templates import (
    build_verification_email
)


@pytest.fixture
def email_context(monkeypatch):

    monkeypatch.setattr(
        service.settings,
        "RESEND_API_KEY",
        SecretStr("re_test_key")
    )

    monkeypatch.setattr(
        service.settings,
        "EMAIL_FROM",
        "QueryMind AI <onboarding@resend.dev>"
    )

    response = Mock()

    response.json.return_value = {
        "id": "test-message-id"
    }

    post = Mock(return_value=response)

    monkeypatch.setattr(
        service.httpx,
        "post",
        post
    )

    return post, response


def test_email_template():

    html = build_verification_email("123456")

    assert "123456" in html
    assert "QueryMind AI" in html
    assert "10 minutes" in html


def test_invalid_template_otp():

    with pytest.raises(ValueError):

        build_verification_email("invalid")


def test_successful_email(email_context):

    post, _ = email_context

    challenge_id = uuid4()

    result = service.send_verification_email(
        "test@example.com",
        "123456",
        challenge_id
    )

    assert result == "test-message-id"

    assert post.call_args.args[0] == (
        service.RESEND_API_URL
    )

    parameters = post.call_args.kwargs

    assert parameters["json"]["to"] == [
        "test@example.com"
    ]

    assert "123456" in parameters["json"]["html"]

    assert parameters["headers"]["Idempotency-Key"] == (
        f"querymind-verification-{challenge_id}"
    )

    assert parameters["timeout"] == 10

    assert parameters["follow_redirects"] is False


@pytest.mark.parametrize(
    "key",
    [
        None,
        SecretStr(""),
        SecretStr("invalid-key")
    ]
)
def test_invalid_configuration(
    email_context,
    monkeypatch,
    key
):

    post, _ = email_context

    monkeypatch.setattr(
        service.settings,
        "RESEND_API_KEY",
        key
    )

    with pytest.raises(service.EmailDeliveryError):

        service.send_verification_email(
            "test@example.com",
            "123456",
            uuid4()
        )

    post.assert_not_called()


def test_invalid_recipient(email_context):

    post, _ = email_context

    with pytest.raises(ValueError):

        service.send_verification_email(
            "invalid-email",
            "123456",
            uuid4()
        )

    post.assert_not_called()


def test_email_timeout(email_context):

    post, _ = email_context

    post.side_effect = httpx.ReadTimeout(
        "Private provider information"
    )

    with pytest.raises(
        service.EmailDeliveryError
    ) as error:

        service.send_verification_email(
            "test@example.com",
            "123456",
            uuid4()
        )

    assert "Private" not in str(error.value)


def test_provider_rejection(email_context):

    _, response = email_context

    request = httpx.Request(
        "POST",
        service.RESEND_API_URL
    )

    response.raise_for_status.side_effect = (
        httpx.HTTPStatusError(
            "Provider rejected request",
            request=request,
            response=httpx.Response(
                403,
                request=request
            )
        )
    )

    with pytest.raises(service.EmailDeliveryError):

        service.send_verification_email(
            "test@example.com",
            "123456",
            uuid4()
        )


def test_missing_message_id(email_context):

    _, response = email_context

    response.json.return_value = {}

    with pytest.raises(service.EmailDeliveryError):

        service.send_verification_email(
            "test@example.com",
            "123456",
            uuid4()
        )
