from app.api.history_recording import HistoryRecordingRoute

from fastapi import APIRouter, Response

from app.schemas.query_api import (
    QueryRequest,
    QueryResponse
)

from app.services.query_service import (
    process_question
)

from app.agents.workflow_manager import (
    workflow_manager
)


router = APIRouter(
    prefix="/api/v1",
    tags=["QueryMind AI"]
)

router.route_class = HistoryRecordingRoute


@router.post(
    "/query",
    response_model=QueryResponse
)
def execute_natural_language_query(
    request: QueryRequest,
    response: Response
):

    result = process_question(
        request.question
    )

    if result.status == "failed":

        response.status_code = 503

    return result


@router.get("/status")
def get_workflow_status():

    status = workflow_manager.get_status()

    return {
        "workflow_initialized": status["initialized"],
        "indexes_initialized": (
            status["indexes"]["initialized"]
        ),
        "keyword_documents": (
            status["indexes"]["keyword_documents"]
        ),
        "indexed_vectors": (
            status["indexes"]["indexed_vectors"]
        )
    }
