import hashlib
import hmac
import re
import secrets

from uuid import UUID


OTP_LENGTH = 6

OTP_TTL_SECONDS = 600

OTP_MAX_ATTEMPTS = 5

OTP_RESEND_COOLDOWN_SECONDS = 60

OTP_PATTERN = re.compile(r"[0-9]{6}")

DIGEST_PATTERN = re.compile(r"[a-f0-9]{64}")

ALLOWED_PURPOSES = {
    "email_verification",
    "password_reset"
}


def generate_otp() -> str:

    return f"{secrets.randbelow(10 ** OTP_LENGTH):06d}"


def validate_otp(otp: str) -> bool:

    return (
        isinstance(otp, str)
        and OTP_PATTERN.fullmatch(otp) is not None
    )


def hash_otp(
    otp: str,
    challenge_id: UUID,
    purpose: str,
    secret_key: bytes
) -> str:

    if not validate_otp(otp):

        raise ValueError("Invalid OTP format.")

    if not isinstance(challenge_id, UUID):

        raise ValueError("Invalid challenge ID.")

    if purpose not in ALLOWED_PURPOSES:

        raise ValueError("Invalid OTP purpose.")

    if (
        not isinstance(secret_key, bytes)
        or len(secret_key) < 32
    ):

        raise ValueError("Invalid OTP security key.")

    message = (
        f"querymind:otp:v1:"
        f"{challenge_id}:{purpose}:{otp}"
    ).encode("utf-8")

    return hmac.new(
        secret_key,
        message,
        hashlib.sha256
    ).hexdigest()


def verify_otp(
    otp: str,
    stored_digest: str,
    challenge_id: UUID,
    purpose: str,
    secret_key: bytes
) -> bool:

    if not validate_otp(otp):

        return False

    if (
        not isinstance(stored_digest, str)
        or DIGEST_PATTERN.fullmatch(stored_digest) is None
    ):

        return False

    calculated_digest = hash_otp(
        otp=otp,
        challenge_id=challenge_id,
        purpose=purpose,
        secret_key=secret_key
    )

    return hmac.compare_digest(
        calculated_digest,
        stored_digest
    )
