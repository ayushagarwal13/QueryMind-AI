from datetime import datetime, timezone
from unittest.mock import Mock
from uuid import uuid4

import json
import pytest

from fastapi import FastAPI, APIRouter, Depends

from fastapi.responses import JSONResponse

from fastapi.testclient import TestClient

from app.api import history_recording as recording

from app.api.auth_dependencies import get_current_user

from app.schemas.auth import UserProfile

from app.services import history_service

from app.repositories.history_repository import (
    HistoryQuotaError
)


PAYLOAD = {
    "question": "Count customers",
    "status": "success",
    "result": {
        "row_count": 1,
        "rows": [[5000]]
    }
}


@pytest.mark.parametrize("status_code", [200, 503])
def test_records_query_response(
    monkeypatch,
    status_code
):

    user_id = uuid4()

    entry_id = uuid4()

    stored = {
        **PAYLOAD,
        "id": str(entry_id),
        "saved": False,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }

    record = Mock(return_value=stored)

    monkeypatch.setattr(
        history_service,
        "record_query",
        record
    )

    response = recording.decorate_query_response(
        JSONResponse(
            PAYLOAD,
            status_code=status_code
        ),
        user_id
    )

    assert response.status_code == status_code

    assert json.loads(response.body) == stored

    assert int(response.headers["content-length"]) == (
        len(response.body)
    )

    record.assert_called_once_with(
        user_id,
        PAYLOAD
    )


def test_ignores_unrelated_response(monkeypatch):

    record = Mock()

    monkeypatch.setattr(
        history_service,
        "record_query",
        record
    )

    response = recording.decorate_query_response(
        JSONResponse({"message": "OK"}),
        uuid4()
    )

    assert json.loads(response.body) == {
        "message": "OK"
    }

    record.assert_not_called()


@pytest.mark.parametrize(
    "error",
    [
        HistoryQuotaError(),
        history_service.HistoryUnavailableError()
    ]
)
def test_history_storage_failure(
    monkeypatch,
    error
):

    monkeypatch.setattr(
        history_service,
        "record_query",
        Mock(side_effect=error)
    )

    response = recording.decorate_query_response(
        JSONResponse(PAYLOAD),
        uuid4()
    )

    data = json.loads(response.body)

    assert response.status_code == 200

    assert data["result"] == PAYLOAD["result"]

    assert "history_warning" in data

    assert "id" not in data


def test_authenticated_route_recording(monkeypatch):

    profile = UserProfile(
        id=uuid4(),
        name="Test User",
        email="test@example.com",
        created_at=datetime.now(timezone.utc)
    )

    record = Mock(return_value={
        **PAYLOAD,
        "id": str(uuid4()),
        "saved": False
    })

    monkeypatch.setattr(
        history_service,
        "record_query",
        record
    )

    router = APIRouter(
        route_class=recording.HistoryRecordingRoute
    )

    @router.post("/query")
    def query():
        return PAYLOAD

    app = FastAPI()

    app.include_router(
        router,
        dependencies=[
            Depends(recording.bind_workspace_user)
        ]
    )

    app.dependency_overrides[get_current_user] = (
        lambda: profile
    )

    with TestClient(app) as client:

        response = client.post("/query")

    assert response.status_code == 200

    assert "id" in response.json()

    record.assert_called_once_with(
        profile.id,
        PAYLOAD
    )
