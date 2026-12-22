import httpx

from uuid import UUID

from email_validator import (
    validate_email,
    EmailNotValidError
)


BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


def send_brevo_email(
    api_key: str,
    sender_email: str,
    sender_name: str,
    recipient: str,
    subject: str,
    html: str,
    message: str,
    challenge_id: UUID,
    timeout: int
) -> str:

    try:

        sender_email = validate_email(
            sender_email,
            check_deliverability=False
        ).normalized

    except EmailNotValidError:

        raise ValueError("Invalid email sender.") from None

    response = httpx.post(
        BREVO_API_URL,
        headers={
            "api-key": api_key,
            "Accept": "application/json",
            "Content-Type": "application/json"
        },
        json={
            "sender": {
                "email": sender_email,
                "name": sender_name
            },
            "to": [
                {"email": recipient}
            ],
            "subject": subject,
            "htmlContent": html,
            "textContent": message,
            "headers": {
                "idempotencyKey": str(challenge_id)
            }
        },
        timeout=timeout,
        follow_redirects=False
    )

    response.raise_for_status()

    data = response.json()

    message_id = (
        data.get("messageId")
        if isinstance(data, dict)
        else None
    )

    if (
        not isinstance(message_id, str)
        or not message_id.strip()
    ):

        raise ValueError("Invalid provider response.")

    return message_id
