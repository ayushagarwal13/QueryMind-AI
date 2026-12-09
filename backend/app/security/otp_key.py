import re

from app.config import settings


KEY_PATTERN = re.compile(r"[0-9a-fA-F]{64}")


class OTPConfigurationError(RuntimeError):
    pass


def get_otp_secret_key() -> bytes:

    secret = settings.OTP_SECRET_KEY

    if secret is None:

        raise OTPConfigurationError(
            "OTP security key is not configured."
        )

    value = secret.get_secret_value()

    if KEY_PATTERN.fullmatch(value) is None:

        raise OTPConfigurationError(
            "Invalid OTP security key configuration."
        )

    return bytes.fromhex(value)
