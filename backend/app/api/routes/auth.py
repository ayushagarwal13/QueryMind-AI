import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response
)

from fastapi.exceptions import RequestValidationError

from fastapi.responses import JSONResponse

from fastapi.routing import APIRoute

from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    UserProfile
)

from app.services import (
    auth_service,
    session_service
)

from app.api.auth_limits import apply_auth_limits

from app.api.auth_dependencies import (
    SESSION_COOKIE_NAME,
    require_trusted_origin,
    get_current_user,
    set_session_cookie,
    clear_session_cookie
)


logger = logging.getLogger(__name__)


class AuthValidationRoute(APIRoute):

    def get_route_handler(self):

        original_handler = super().get_route_handler()

        async def custom_handler(request: Request):

            try:

                response = await original_handler(request)

            except RequestValidationError:

                response = JSONResponse(
                    status_code=422,
                    content={
                        "detail": (
                            "Invalid authentication request. "
                            "Please check your input."
                        )
                    }
                )

            except HTTPException as error:

                error.headers = {
                    **(error.headers or {}),
                    "Cache-Control": "no-store"
                }

                raise

            response.headers["Cache-Control"] = "no-store"

            return response

        return custom_handler


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
    route_class=AuthValidationRoute
)


@router.post(
    "/register",
    response_model=UserProfile,
    status_code=201,
    dependencies=[Depends(require_trusted_origin)]
)
def register(
    request: RegisterRequest,
    http_request: Request
):

    apply_auth_limits(
        http_request,
        "register",
        str(request.email)
    )

    try:

        return auth_service.register_user(request)

    except auth_service.DuplicateUserError:

        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        ) from None

    except auth_service.RegistrationUnavailableError:

        raise HTTPException(
            status_code=503,
            detail="Registration is currently unavailable."
        ) from None

    except Exception as error:

        logger.warning(
            "Registration failure: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to complete registration."
        ) from None


@router.post(
    "/login",
    response_model=UserProfile,
    dependencies=[Depends(require_trusted_origin)]
)
def login(
    request: LoginRequest,
    response: Response,
    http_request: Request
):

    apply_auth_limits(
        http_request,
        "login",
        str(request.email)
    )

    try:

        result = session_service.login_user(request)

        set_session_cookie(
            response,
            result.session_token
        )

        return result.profile

    except session_service.EmailVerificationRequiredError:

        raise HTTPException(
            status_code=403,
            detail="Email verification required."
        ) from None

    except session_service.InvalidCredentialsError:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        ) from None

    except session_service.SessionUnavailableError:

        raise HTTPException(
            status_code=503,
            detail="Authentication is currently unavailable."
        ) from None

    except Exception as error:

        logger.warning(
            "Unexpected login failure: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to complete login."
        ) from None


@router.get(
    "/me",
    response_model=UserProfile
)
def current_user(
    profile: UserProfile = Depends(get_current_user)
):

    return profile


@router.post(
    "/logout",
    status_code=204,
    response_class=Response,
    dependencies=[Depends(require_trusted_origin)]
)
def logout(request: Request):

    session_token = request.cookies.get(
        SESSION_COOKIE_NAME
    )

    if session_token:

        try:

            session_service.logout_user(session_token)

        except session_service.SessionUnavailableError:

            raise HTTPException(
                status_code=503,
                detail="Authentication is currently unavailable."
            ) from None

        except Exception as error:

            logger.warning(
                "Unexpected logout failure: %s",
                type(error).__name__
            )

            raise HTTPException(
                status_code=500,
                detail="Unable to complete logout."
            ) from None

    response = Response(status_code=204)

    clear_session_cookie(response)

    return response
