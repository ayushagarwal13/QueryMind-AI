from app.api.query_budget import enforce_query_budget

from app.api.routes.admin import router as admin_router

from app.api.history_recording import bind_workspace_user
from app.api.routes.workspace_history import router as workspace_history_router

from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, Request

from app.api.routes.health import router as health_router

from app.api.routes.query import router as query_router

from app.api.routes.schema_summary import (
    router as schema_summary_router
)

from app.api.routes.configuration import (
    router as configuration_router
)

from app.api.routes.auth import router as auth_router

from app.api.routes.verification import (
    router as verification_router
)

from app.api.routes.password_reset import (
    router as password_reset_router
)

from app.api.auth_dependencies import (
    get_current_user,
    require_trusted_origin
)

from app.agents.workflow_manager import workflow_manager

from app.db.startup_validation import (
    validate_reader_connection
)


@asynccontextmanager
async def lifespan(app: FastAPI):

    validate_reader_connection()

    workflow_manager.get_graph()

    yield


def require_trusted_write_origin(
    request: Request
) -> None:

    if request.method not in {
        "GET",
        "HEAD",
        "OPTIONS"
    }:

        require_trusted_origin(request)


app = FastAPI(
    title="QueryMind AI",
    description=(
        "Enterprise Agentic RAG-Powered "
        "Database Intelligence Platform"
    ),
    version="1.0.0",
    lifespan=lifespan
)


@app.middleware("http")
async def prevent_api_caching(request, call_next):

    response = await call_next(request)

    if request.url.path.startswith("/api/v1/"):

        response.headers["Cache-Control"] = "no-store"

    return response


app.include_router(health_router)

app.include_router(auth_router)

app.include_router(verification_router)

app.include_router(password_reset_router)

app.include_router(workspace_history_router)

app.include_router(admin_router)


app.include_router(
    query_router,
    dependencies=[
        Depends(get_current_user),
        Depends(bind_workspace_user),
        Depends(require_trusted_write_origin),
        Depends(enforce_query_budget)
    ]
)


app.include_router(
    schema_summary_router,
    dependencies=[
        Depends(get_current_user)
    ]
)


app.include_router(
    configuration_router,
    dependencies=[
        Depends(get_current_user)
    ]
)
