import logging

from fastapi import HTTPException, Request, Response

from app.config import settings

from app.schemas.auth import UserProfile

from app.services import session_service


logger = logging.getLogger(__name__)


SESSION_COOKIE_NAME = "querymind_session"


# TRUSTED ORIGIN VALIDATION

def require_trusted_origin(request: Request) -> None:

    origin = request.headers.get("origin")

    if (
        not origin
        or origin not in settings.AUTH_ALLOWED_ORIGINS
    ):

        raise HTTPException(
            status_code=403,
            detail="Untrusted request origin."
        )


# SET AUTHENTICATION COOKIE

def set_session_cookie(
    response: Response,
    session_token: str
) -> None:

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        max_age=session_service.SESSION_TTL_SECONDS,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite="lax",
        path="/"
    )


# CLEAR AUTHENTICATION COOKIE

def clear_session_cookie(
    response: Response
) -> None:

    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite="lax",
        path="/"
    )


# AUTHENTICATED USER DEPENDENCY

def get_current_user(
    request: Request
) -> UserProfile:

    session_token = request.cookies.get(
        SESSION_COOKIE_NAME
    )

    if not session_token:

        raise HTTPException(
            status_code=401,
            detail="Authentication required."
        )

    try:

        profile = session_service.authenticate_session(
            session_token
        )

    except session_service.SessionUnavailableError:

        raise HTTPException(
            status_code=503,
            detail="Authentication is currently unavailable."
        ) from None

    except Exception as error:

        logger.warning(
            "Unexpected authentication failure: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to authenticate request."
        ) from None

    if profile is None:

        raise HTTPException(
            status_code=401,
            detail="Authentication required."
        )

    return profile
