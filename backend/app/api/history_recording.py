import json
import logging

from fastapi import Depends, Request, Response

from fastapi.routing import APIRoute

from starlette.concurrency import run_in_threadpool

from app.api.auth_dependencies import get_current_user

from app.schemas.auth import (
    UserProfile,
    DEMO_EMAIL
)

from app.services import history_service

from app.repositories.history_repository import HistoryQuotaError


logger = logging.getLogger(__name__)


# =========================================
# WORKSPACE USER BINDING
# =========================================

def bind_workspace_user(
    request: Request,
    profile: UserProfile = Depends(get_current_user)
) -> None:

    request.state.workspace_user_id = profile.id

    request.state.workspace_is_demo = (
        str(profile.email).strip().lower() == DEMO_EMAIL
    )


# =========================================
# QUERY HISTORY RECORDING
# =========================================

def decorate_query_response(
    response: Response,
    user_id
) -> Response:

    if response.status_code not in {200, 503}:
        return response

    content_type = response.headers.get(
        "content-type",
        ""
    )

    if "application/json" not in content_type:
        return response

    try:

        payload = json.loads(response.body)

    except (ValueError, AttributeError, TypeError):

        return response

    if (
        not isinstance(payload, dict)
        or "question" not in payload
        or "status" not in payload
    ):
        return response

    try:

        payload = history_service.record_query(
            user_id,
            payload
        )

    except HistoryQuotaError:

        payload["history_warning"] = (
            "This result is too large to retain "
            "in your query history."
        )

    except (
        history_service.HistoryUnavailableError,
        ValueError,
        TypeError
    ) as error:

        logger.warning(
            "Query history persistence failed: %s",
            type(error).__name__
        )

        payload["history_warning"] = (
            "Query completed, but its history "
            "could not be saved."
        )

    body = json.dumps(
        payload,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":")
    ).encode("utf-8")

    response.body = body

    response.headers["content-length"] = str(len(body))

    return response


# =========================================
# HISTORY RECORDING ROUTE
# =========================================

class HistoryRecordingRoute(APIRoute):

    def get_route_handler(self):

        original_handler = super().get_route_handler()

        async def handler(request: Request):

            response = await original_handler(request)

            user_id = getattr(
                request.state,
                "workspace_user_id",
                None
            )

            is_demo = getattr(
                request.state,
                "workspace_is_demo",
                False
            )

            if (
                request.method != "POST"
                or not request.url.path.endswith("/query")
                or user_id is None
                or is_demo
            ):
                return response

            return await run_in_threadpool(
                decorate_query_response,
                response,
                user_id
            )

        return handler
