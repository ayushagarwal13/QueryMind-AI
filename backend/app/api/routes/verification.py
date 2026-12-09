import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request
)

from app.api.auth_dependencies import require_trusted_origin
from app.api.routes.auth import AuthValidationRoute

from app.schemas.verification import (
    RequestVerificationRequest,
    VerifyEmailRequest,
    VerificationChallengeResponse,
    VerificationResponse
)

from app.services import (
    email_verification_service,
    email_service,
    verification_credentials_service,
    rate_limit_service
)

from app.security.otp_security import (
    OTP_TTL_SECONDS,
    OTP_RESEND_COOLDOWN_SECONDS
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
    route_class=AuthValidationRoute,
    dependencies=[Depends(require_trusted_origin)]
)


# RATE LIMIT HELPER

def check_rate_limit(
    scope: str,
    subject: str,
    max_requests: int,
    window_seconds: int
) -> None:

    try:

        rate_limit_service.enforce_rate_limit(
            scope=scope,
            subject=subject,
            max_requests=max_requests,
            window_seconds=window_seconds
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


# CLIENT ADDRESS

def get_client_address(request: Request) -> str:

    if request.client is None:

        return "unknown"

    return request.client.host


# ACCOUNT CREDENTIALS

def get_verification_user(email: str, password: str):

    try:

        return (
            verification_credentials_service
            .require_verification_credentials(
                email,
                password
            )
        )

    except (
        verification_credentials_service
        .InvalidVerificationCredentialsError
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        ) from None

    except (
        verification_credentials_service
        .VerificationCredentialsUnavailableError
    ):

        raise HTTPException(
            status_code=503,
            detail="Account verification is currently unavailable."
        ) from None


# REQUEST OR RESEND OTP

@router.post(
    "/request-verification",
    response_model=VerificationChallengeResponse
)
def request_verification(
    payload: RequestVerificationRequest,
    request: Request
):

    email = str(payload.email)

    check_rate_limit(
        "verification_send_ip",
        get_client_address(request),
        20,
        3600
    )

    check_rate_limit(
        "verification_send_email",
        email,
        5,
        3600
    )

    user_id = get_verification_user(
        email,
        payload.password.get_secret_value()
    )

    try:

        issued = (
            email_verification_service
            .issue_email_verification(user_id)
        )

        # Platform-wide budget protection.
        check_rate_limit(
            "verification_send_global",
            "all_users",
            80,
            86400
        )

        email_service.send_verification_email(
            recipient=issued.email,
            otp=issued.otp,
            challenge_id=issued.challenge_id
        )

        return VerificationChallengeResponse(
            challenge_id=issued.challenge_id,
            message="Verification code sent.",
            valid_for_seconds=OTP_TTL_SECONDS,
            resend_cooldown_seconds=(
                OTP_RESEND_COOLDOWN_SECONDS
            )
        )

    except (
        email_verification_service
        .VerificationNotEligibleError
    ):

        raise HTTPException(
            status_code=409,
            detail="Account is not eligible for verification."
        ) from None

    except (
        email_verification_service
        .VerificationCooldownError
    ):

        raise HTTPException(
            status_code=429,
            detail="Please wait before requesting another code."
        ) from None

    except (
        email_verification_service.VerificationUnavailableError,
        email_service.EmailDeliveryError
    ):

        raise HTTPException(
            status_code=503,
            detail="Unable to send verification email. Please try again later."
        ) from None

    except HTTPException:

        raise

    except Exception as error:

        logger.warning(
            "Unexpected verification request failure: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to complete verification request."
        ) from None


# VERIFY OTP

@router.post(
    "/verify-email",
    response_model=VerificationResponse
)
def verify_email(
    payload: VerifyEmailRequest,
    request: Request
):

    email = str(payload.email)

    check_rate_limit(
        "verification_submit_ip",
        get_client_address(request),
        40,
        3600
    )

    check_rate_limit(
        "verification_submit_email",
        email,
        15,
        3600
    )

    user_id = get_verification_user(
        email,
        payload.password.get_secret_value()
    )

    try:

        verified = email_verification_service.verify_email(
            user_id=user_id,
            challenge_id=payload.challenge_id,
            otp=payload.otp.get_secret_value()
        )

    except (
        email_verification_service
        .VerificationUnavailableError
    ):

        raise HTTPException(
            status_code=503,
            detail="Email verification is currently unavailable."
        ) from None

    if not verified:

        raise HTTPException(
            status_code=400,
            detail="Invalid or expired verification code."
        )

    return VerificationResponse(
        verified=True,
        message="Email address verified successfully."
    )
