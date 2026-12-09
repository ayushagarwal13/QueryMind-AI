from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from pydantic import (
    BaseModel,
    ConfigDict,
    StrictBool
)

from app.api.auth_dependencies import (
    get_current_user,
    require_trusted_origin
)

from app.schemas.auth import UserProfile

from app.services import admin_service

from app.repositories.admin_repository import (
    AdminAccessDeniedError
)


router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Administration"]
)


class AccountStatusRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    active: StrictBool


def perform(operation, *args):

    try:

        return operation(*args)

    except AdminAccessDeniedError:

        raise HTTPException(
            status_code=403,
            detail="Administrator access required."
        ) from None

    except admin_service.AdminUnavailableError:

        raise HTTPException(
            status_code=503,
            detail="Administration is currently unavailable."
        ) from None


def require_managed_result(result):

    if result is None:

        raise HTTPException(
            status_code=404,
            detail="Managed account not found."
        )

    return result


@router.get("/access")
def access(
    user: UserProfile = Depends(get_current_user)
):

    return {
        "is_admin": perform(
            admin_service.check_admin_access,
            user.id
        )
    }


@router.get("/summary")
def summary(
    user: UserProfile = Depends(get_current_user)
):

    return perform(
        admin_service.get_summary,
        user.id
    )


@router.get("/users")
def users(
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0, le=100000),
    user: UserProfile = Depends(get_current_user)
):

    return perform(
        admin_service.get_users,
        user.id,
        limit,
        offset
    )


@router.get("/audit")
def audit(
    limit: int = Query(50, ge=1, le=100),
    user: UserProfile = Depends(get_current_user)
):

    return {
        "events": perform(
            admin_service.get_events,
            user.id,
            limit
        )
    }


@router.patch(
    "/users/{target_id}/status",
    dependencies=[Depends(require_trusted_origin)]
)
def account_status(
    target_id: UUID,
    payload: AccountStatusRequest,
    user: UserProfile = Depends(get_current_user)
):

    result = perform(
        admin_service.change_account_status,
        user.id,
        target_id,
        payload.active
    )

    return require_managed_result(result)


@router.post(
    "/users/{target_id}/revoke-sessions",
    dependencies=[Depends(require_trusted_origin)]
)
def revoke_sessions(
    target_id: UUID,
    user: UserProfile = Depends(get_current_user)
):

    result = perform(
        admin_service.revoke_account_sessions,
        user.id,
        target_id
    )

    return require_managed_result(result)
