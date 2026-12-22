from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response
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

from app.schemas.auth import (
    UserProfile,
    DEMO_EMAIL
)

from app.services import history_service

from app.repositories.history_repository import HistoryQuotaError


router = APIRouter(
    prefix="/api/v1/history",
    tags=["Workspace History"]
)


class SavedStatusRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    saved: StrictBool


# =========================================
# DEMO ACCOUNT PROTECTION
# =========================================

def is_demo_user(user: UserProfile) -> bool:

    return (
        str(user.email).strip().lower() == DEMO_EMAIL
    )


def require_history_access(user: UserProfile) -> None:

    if is_demo_user(user):

        raise HTTPException(
            status_code=403,
            detail=(
                "Persistent query history is disabled "
                "for the public demo account."
            )
        )


# =========================================
# HISTORY OPERATION HANDLER
# =========================================

def perform(operation, *args):

    try:

        return operation(*args)

    except HistoryQuotaError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        ) from None

    except history_service.HistoryUnavailableError:

        raise HTTPException(
            status_code=503,
            detail="Query history is currently unavailable."
        ) from None


# =========================================
# LIST QUERY HISTORY
# =========================================

@router.get("")
def history(
    user: UserProfile = Depends(get_current_user)
):

    if is_demo_user(user):

        return {
            "entries": []
        }

    return {
        "entries": perform(
            history_service.get_history,
            user.id
        )
    }


# =========================================
# QUERY HISTORY DETAILS
# =========================================

@router.get("/{entry_id}")
def history_detail(
    entry_id: UUID,
    user: UserProfile = Depends(get_current_user)
):

    require_history_access(user)

    entry = perform(
        history_service.get_entry,
        user.id,
        entry_id
    )

    if entry is None:

        raise HTTPException(
            status_code=404,
            detail="Query result not found."
        )

    return entry


# =========================================
# SAVE QUERY RESULT
# =========================================

@router.patch(
    "/{entry_id}/saved",
    dependencies=[Depends(require_trusted_origin)]
)
def save_result(
    entry_id: UUID,
    payload: SavedStatusRequest,
    user: UserProfile = Depends(get_current_user)
):

    require_history_access(user)

    result = perform(
        history_service.set_saved,
        user.id,
        entry_id,
        payload.saved
    )

    if result is None:

        raise HTTPException(
            status_code=404,
            detail="Query result not found."
        )

    return result


# =========================================
# DELETE QUERY RESULT
# =========================================

@router.delete(
    "/{entry_id}",
    status_code=204,
    response_class=Response,
    dependencies=[Depends(require_trusted_origin)]
)
def delete_result(
    entry_id: UUID,
    user: UserProfile = Depends(get_current_user)
):

    require_history_access(user)

    deleted = perform(
        history_service.delete_entry,
        user.id,
        entry_id
    )

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="Query result not found."
        )

    return Response(status_code=204)
