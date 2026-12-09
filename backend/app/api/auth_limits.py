from fastapi import HTTPException, Request

from app.services import rate_limit_service


POLICIES = {

    "login": (30, 10, 900),

    "register": (10, 3, 3600),

    "reset_request": (10, 3, 3600),

    "reset_submit": (40, 15, 3600)

}


def apply_auth_limits(
    request: Request,
    action: str,
    email: str
) -> None:

    ip_limit, email_limit, window = POLICIES[action]

    address = (
        request.client.host
        if request.client
        else "unknown"
    )

    try:

        rate_limit_service.enforce_rate_limit(
            scope=f"{action}_ip",
            subject=address,
            max_requests=ip_limit,
            window_seconds=window
        )

        rate_limit_service.enforce_rate_limit(
            scope=f"{action}_email",
            subject=email.strip().lower(),
            max_requests=email_limit,
            window_seconds=window
        )

    except rate_limit_service.RateLimitExceededError:

        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later."
        ) from None

    except rate_limit_service.RateLimitUnavailableError:

        raise HTTPException(
            status_code=503,
            detail="Request validation is currently unavailable."
        ) from None
