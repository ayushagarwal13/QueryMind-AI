import pytest

from pydantic import SecretStr

from app.config import settings

from app.security.otp_key import (
    get_otp_secret_key,
    OTPConfigurationError
)


def test_valid_otp_key(monkeypatch):

    monkeypatch.setattr(
        settings,
        "OTP_SECRET_KEY",
        SecretStr("ab" * 32)
    )

    key = get_otp_secret_key()

    assert isinstance(key, bytes)

    assert len(key) == 32

    assert key == bytes.fromhex("ab" * 32)


@pytest.mark.parametrize(
    "value",
    [
        None,
        SecretStr("short-key"),
        SecretStr("z" * 64)
    ]
)
def test_invalid_otp_key(monkeypatch, value):

    monkeypatch.setattr(
        settings,
        "OTP_SECRET_KEY",
        value
    )

    with pytest.raises(OTPConfigurationError):

        get_otp_secret_key()
