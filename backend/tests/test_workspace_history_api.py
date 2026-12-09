from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings

from app.api.routes import workspace_history as api

from app.api.auth_dependencies import get_current_user

from app.schemas.auth import UserProfile

from app.services import history_service

from app.repositories.history_repository import (
    HistoryQuotaError
)


BASE = "/api/v1/history"

ORIGIN = "http://127.0.0.1:5173"


@pytest.fixture
def context(monkeypatch):

    user = UserProfile(
        id=uuid4(),
        name="Test User",
        email="test@example.com",
        created_at=datetime.now(timezone.utc)
    )

    entry_id = uuid4()

    entry = {
        "id": str(entry_id),
        "question": "Count customers",
        "status": "success",
        "saved": False,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }

    mocks = {
        "get_history": Mock(return_value=[entry]),
        "get_entry": Mock(return_value=entry),
        "set_saved": Mock(return_value={
            "saved": True,
            "retained": True
        }),
        "delete_entry": Mock(return_value=True)
    }

    for name, mock in mocks.items():

        monkeypatch.setattr(
            history_service,
            name,
            mock
        )

    monkeypatch.setattr(
        settings,
        "AUTH_ALLOWED_ORIGINS",
        [ORIGIN]
    )

    app = FastAPI()

    app.include_router(api.router)

    app.dependency_overrides[get_current_user] = (
        lambda: user
    )

    with TestClient(app) as client:

        yield SimpleNamespace(
            app=app,
            client=client,
            user=user,
            entry_id=entry_id,
            entry=entry,
            **mocks
        )


def test_list_history(context):

    response = context.client.get(BASE)

    assert response.status_code == 200

    assert response.json()["entries"] == [
        context.entry
    ]

    context.get_history.assert_called_once_with(
        context.user.id
    )


def test_history_detail(context):

    response = context.client.get(
        f"{BASE}/{context.entry_id}"
    )

    assert response.status_code == 200

    context.get_entry.assert_called_once_with(
        context.user.id,
        context.entry_id
    )


def test_missing_or_foreign_result(context):

    context.get_entry.return_value = None

    response = context.client.get(
        f"{BASE}/{context.entry_id}"
    )

    assert response.status_code == 404


def test_save_result(context):

    response = context.client.patch(
        f"{BASE}/{context.entry_id}/saved",
        headers={"Origin": ORIGIN},
        json={"saved": True}
    )

    assert response.status_code == 200

    assert response.json()["saved"] is True

    context.set_saved.assert_called_once_with(
        context.user.id,
        context.entry_id,
        True
    )


def test_delete_result(context):

    response = context.client.delete(
        f"{BASE}/{context.entry_id}",
        headers={"Origin": ORIGIN}
    )

    assert response.status_code == 204

    context.delete_entry.assert_called_once_with(
        context.user.id,
        context.entry_id
    )


@pytest.mark.parametrize(
    "method,suffix",
    [
        ("PATCH", "/saved"),
        ("DELETE", "")
    ]
)
def test_missing_origin(context, method, suffix):

    options = {}

    if method == "PATCH":
        options["json"] = {"saved": True}

    response = context.client.request(
        method,
        f"{BASE}/{context.entry_id}{suffix}",
        **options
    )

    assert response.status_code == 403

    context.set_saved.assert_not_called()
    context.delete_entry.assert_not_called()


@pytest.mark.parametrize(
    "method,suffix",
    [
        ("GET", "list"),
        ("GET", ""),
        ("PATCH", "/saved"),
        ("DELETE", "")
    ]
)
def test_requires_authentication(
    context,
    method,
    suffix
):

    context.app.dependency_overrides.clear()

    endpoint = (
        BASE
        if suffix == "list"
        else f"{BASE}/{context.entry_id}{suffix}"
    )

    options = {
        "headers": {"Origin": ORIGIN}
    }

    if method == "PATCH":
        options["json"] = {"saved": True}

    response = context.client.request(
        method,
        endpoint,
        **options
    )

    assert response.status_code == 401

    context.get_history.assert_not_called()
    context.get_entry.assert_not_called()
    context.set_saved.assert_not_called()
    context.delete_entry.assert_not_called()


def test_saved_quota(context):

    context.set_saved.side_effect = (
        HistoryQuotaError(
            "Maximum 20 saved results allowed."
        )
    )

    response = context.client.patch(
        f"{BASE}/{context.entry_id}/saved",
        headers={"Origin": ORIGIN},
        json={"saved": True}
    )

    assert response.status_code == 409


def test_database_unavailable(context):

    context.get_history.side_effect = (
        history_service.HistoryUnavailableError()
    )

    response = context.client.get(BASE)

    assert response.status_code == 503


def test_invalid_saved_payload(context):

    response = context.client.patch(
        f"{BASE}/{context.entry_id}/saved",
        headers={"Origin": ORIGIN},
        json={"saved": "yes"}
    )

    assert response.status_code == 422

    context.set_saved.assert_not_called()
