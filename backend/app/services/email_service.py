import logging

from uuid import UUID

import httpx

from email_validator import (
    validate_email,
    EmailNotValidError
)

from app.config import settings

from app.templates.email_templates import (
    build_verification_email
)

from app.security.otp_security import validate_otp


logger = logging.getLogger(__name__)

RESEND_API_URL = "https://api.resend.com/emails"

EMAIL_TIMEOUT_SECONDS = 10


class EmailDeliveryError(RuntimeError):
    pass


def _send_otp_email(
    recipient: str,
    otp: str,
    challenge_id: UUID,
    purpose: str
) -> str:

    key = settings.RESEND_API_KEY

    if (
        key is None
        or not key.get_secret_value().startswith("re_")
        or not settings.EMAIL_FROM.strip()
    ):

        raise EmailDeliveryError(
            "Email service is not configured."
        )

    if not isinstance(challenge_id, UUID):

        raise ValueError("Invalid challenge identifier.")

    if not validate_otp(otp):

        raise ValueError("Invalid OTP.")

    try:

        recipient = validate_email(
            recipient,
            check_deliverability=False
        ).normalized

    except EmailNotValidError:

        raise ValueError(
            "Invalid email recipient."
        ) from None

    if purpose == "verification":

        subject = "Verify your QueryMind AI account"

        html = build_verification_email(otp)

        message = (
            f"Your QueryMind AI verification code is {otp}. "
            "It expires in 10 minutes."
        )

    elif purpose == "password-reset":

        subject = "Reset your QueryMind AI password"

        html = f"""
        <div style="
            background:#0b1220;
            color:#e2e8f0;
            padding:32px;
            font-family:Arial,sans-serif;
        ">
            <div style="
                max-width:480px;
                margin:auto;
                background:#111c2b;
                padding:28px;
                border-radius:14px;
            ">
                <h2 style="color:#2dd4bf;">
                    QueryMind AI
                </h2>
                <h3>Reset your password</h3>
                <p>
                    Use the following code to recover
                    access to your account.
                </p>
                <div style="
                    padding:20px;
                    font-size:34px;
                    letter-spacing:8px;
                    text-align:center;
                    color:#2dd4bf;
                    background:#0b1220;
                    border-radius:10px;
                ">
                    {otp}
                </div>
                <p>This code expires in 10 minutes.</p>
                <p>
                    Do not share this code with anyone.
                    If you did not request a password
                    reset, ignore this email.
                </p>
                <hr style="border-color:#334155;">
                <small>
                    QueryMind AI — Secure Data Intelligence
                </small>
            </div>
        </div>
        """

        message = (
            f"Your QueryMind AI password reset code is {otp}. "
            "It expires in 10 minutes. Do not share this code."
        )

    else:

        raise ValueError("Invalid email purpose.")

    try:

        response = httpx.post(
            RESEND_API_URL,
            headers={
                "Authorization": (
                    f"Bearer {key.get_secret_value()}"
                ),
                "Content-Type": "application/json",
                "Idempotency-Key": (
                    f"querymind-{purpose}-{challenge_id}"
                )
            },
            json={
                "from": settings.EMAIL_FROM,
                "to": [recipient],
                "subject": subject,
                "html": html,
                "text": message
            },
            timeout=EMAIL_TIMEOUT_SECONDS,
            follow_redirects=False
        )

        response.raise_for_status()

        data = response.json()

        message_id = (
            data.get("id")
            if isinstance(data, dict)
            else None
        )

        if (
            not isinstance(message_id, str)
            or not message_id.strip()
        ):

            raise ValueError(
                "Invalid provider response."
            )

        return message_id

    except (httpx.HTTPError, ValueError) as error:

        logger.warning(
            "Email delivery failed: %s",
            type(error).__name__
        )

        raise EmailDeliveryError(
            "Unable to deliver email."
        ) from None


def send_verification_email(
    recipient: str,
    otp: str,
    challenge_id: UUID
) -> str:

    return _send_otp_email(
        recipient,
        otp,
        challenge_id,
        "verification"
    )


def send_password_reset_email(
    recipient: str,
    otp: str,
    challenge_id: UUID
) -> str:

    return _send_otp_email(
        recipient,
        otp,
        challenge_id,
        "password-reset"
    )
