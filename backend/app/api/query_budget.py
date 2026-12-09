from fastapi import Depends, HTTPException, Request

from app.api.auth_dependencies import get_current_user

from app.schemas.auth import UserProfile

from app.services import rate_limit_service


QUERY_POLICIES = (
    ("query_user_hourly", 20, 3600),
    ("query_user_daily", 50, 86400),
    ("query_platform_daily", 100, 86400)
)


def enforce_query_budget(
    request: Request,
    user: UserProfile = Depends(get_current_user)
) -> None:

    if (
        request.method != "POST"
        or request.url.path.rstrip("/") != "/api/v1/query"
    ):
        return

    try:

        for scope, limit, window in QUERY_POLICIES:

            subject = (
                "all_users"
                if scope == "query_platform_daily"
                else str(user.id)
            )

            rate_limit_service.enforce_rate_limit(
                scope=scope,
                subject=subject,
                max_requests=limit,
                window_seconds=window
            )

    except rate_limit_service.RateLimitExceededError:

        raise HTTPException(
            status_code=429,
            detail=(
                "Query usage limit reached. "
                "Please try again later."
            )
        ) from None

    except rate_limit_service.RateLimitUnavailableError:

        raise HTTPException(
            status_code=503,
            detail="Query execution is temporarily unavailable."
        ) from None
