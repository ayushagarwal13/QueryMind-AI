from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request
)

from app.api.routes.auth import AuthValidationRoute

from app.api.auth_dependencies import require_trusted_origin

from app.api.auth_limits import apply_auth_limits

from app.schemas.password_reset import (
    RequestPasswordReset,
    CompletePasswordReset,
    PasswordResetResponse
)

from app.services import password_reset_service


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
    route_class=AuthValidationRoute,
    dependencies=[Depends(require_trusted_origin)]
)


@router.post(
    "/forgot-password",
    status_code=202,
    response_model=PasswordResetResponse
)
def forgot_password(
    payload: RequestPasswordReset,
    request: Request,
    background_tasks: BackgroundTasks
):

    email = str(payload.email)

    apply_auth_limits(
        request,
        "reset_request",
        email
    )

    background_tasks.add_task(
        password_reset_service.request_password_reset,
        email
    )

    return PasswordResetResponse(
        message=(
            "If an eligible account exists, "
            "a password reset code will be sent."
        )
    )


@router.post(
    "/reset-password",
    response_model=PasswordResetResponse
)
def reset_password(
    payload: CompletePasswordReset,
    request: Request
):

    email = str(payload.email)

    apply_auth_limits(
        request,
        "reset_submit",
        email
    )

    try:

        success = (
            password_reset_service.complete_password_reset(
                email=email,
                otp=payload.otp.get_secret_value(),
                new_password=(
                    payload.new_password.get_secret_value()
                )
            )
        )

    except (
        password_reset_service
        .PasswordResetUnavailableError
    ):

        raise HTTPException(
            status_code=503,
            detail="Password recovery is currently unavailable."
        ) from None

    if not success:

        raise HTTPException(
            status_code=400,
            detail="Invalid or expired recovery code."
        )

    return PasswordResetResponse(
        message=(
            "Password reset successfully. "
            "Please sign in with your new password."
        )
    )
