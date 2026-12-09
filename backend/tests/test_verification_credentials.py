from types import SimpleNamespace
from unittest.mock import Mock, MagicMock
from uuid import uuid4

import pytest

from sqlalchemy.exc import SQLAlchemyError

from app.services import (
    verification_credentials_service as service
)


@pytest.fixture
def context(monkeypatch):

    user = SimpleNamespace(
        profile=SimpleNamespace(id=uuid4()),
        password_hash="test-password-hash",
        is_active=True
    )

    engine = MagicMock()

    connection = Mock()

    engine.connect.return_value \
        .__enter__.return_value = connection

    get_user = Mock(return_value=user)

    verify = Mock(return_value=True)

    monkeypatch.setattr(
        service,
        "get_app_engine",
        lambda: engine
    )

    monkeypatch.setattr(
        service,
        "get_user_by_email",
        get_user
    )

    monkeypatch.setattr(
        service,
        "verify_password",
        verify
    )

    return SimpleNamespace(
        user=user,
        get_user=get_user,
        verify=verify
    )


def test_valid_credentials(context):

    result = service.require_verification_credentials(
        "test@example.com",
        "test-password"
    )

    assert result == context.user.profile.id


@pytest.mark.parametrize(
    "scenario",
    ["missing", "incorrect", "inactive"]
)
def test_invalid_credentials(context, scenario):

    if scenario == "missing":

        context.get_user.return_value = None

    elif scenario == "incorrect":

        context.verify.return_value = False

    else:

        context.user.is_active = False

    with pytest.raises(
        service.InvalidVerificationCredentialsError
    ):

        service.require_verification_credentials(
            "test@example.com",
            "test-password"
        )

    context.verify.assert_called_once()

    if scenario == "missing":

        assert context.verify.call_args.args[1] == (
            service.DUMMY_PASSWORD_HASH
        )


def test_database_failure(context):

    context.get_user.side_effect = SQLAlchemyError(
        "Private database details"
    )

    with pytest.raises(
        service.VerificationCredentialsUnavailableError
    ) as error:

        service.require_verification_credentials(
            "test@example.com",
            "test-password"
        )

    assert "Private database details" not in str(
        error.value
    )
