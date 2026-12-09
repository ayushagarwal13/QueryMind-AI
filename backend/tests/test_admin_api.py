from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings

from app.api.routes import admin as api

from app.api.auth_dependencies import get_current_user

from app.schemas.auth import UserProfile

from app.services import admin_service

from app.repositories.admin_repository import (
    AdminAccessDeniedError
)


BASE = "/api/v1/admin"

ORIGIN = "http://127.0.0.1:5173"

TARGET = uuid4()


OPERATIONS = [
    ("GET", "/summary", "get_summary"),
    ("GET", "/users", "get_users"),
    ("GET", "/audit", "get_events"),
    (
        "PATCH",
        f"/users/{TARGET}/status",
        "change_account_status"
    ),
    (
        "POST",
        f"/users/{TARGET}/revoke-sessions",
        "revoke_account_sessions"
    )
]


@pytest.fixture
def context(monkeypatch):

    profile = UserProfile(
        id=uuid4(),
        name="Administrator",
        email="admin@example.com",
        created_at=datetime.now(timezone.utc)
    )

    mocks = {

        "check_admin_access": Mock(
            return_value=True
        ),

        "get_summary": Mock(
            return_value={"registered_users": 2}
        ),

        "get_users": Mock(
            return_value={
                "users": [],
                "has_more": False
            }
        ),

        "get_events": Mock(
            return_value=[]
        ),

        "change_account_status": Mock(
            return_value={
                "is_active": False,
                "revoked_sessions": 1
            }
        ),

        "revoke_account_sessions": Mock(
            return_value={"revoked_sessions": 1}
        )
    }

    for name, mock in mocks.items():

        monkeypatch.setattr(
            admin_service,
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
        lambda: profile
    )

    with TestClient(app) as client:

        yield SimpleNamespace(
            app=app,
            client=client,
            profile=profile,
            **mocks
        )


def request(
    context,
    method,
    suffix,
    trusted=True
):

    options = {}

    if trusted:

        options["headers"] = {
            "Origin": ORIGIN
        }

    if method == "PATCH":

        options["json"] = {
            "active": False
        }

    return context.client.request(
        method,
        BASE + suffix,
        **options
    )


@pytest.mark.parametrize(
    "allowed",
    [True, False]
)
def test_admin_access(context, allowed):

    context.check_admin_access.return_value = allowed

    response = request(
        context,
        "GET",
        "/access"
    )

    assert response.status_code == 200

    assert response.json() == {
        "is_admin": allowed
    }


@pytest.mark.parametrize(
    "method,suffix,operation",
    OPERATIONS
)
def test_admin_operations(
    context,
    method,
    suffix,
    operation
):

    response = request(
        context,
        method,
        suffix
    )

    assert response.status_code == 200

    mock = getattr(context, operation)

    mock.assert_called_once()

    assert mock.call_args.args[0] == (
        context.profile.id
    )

    if method == "PATCH":

        assert mock.call_args.args[1:] == (
            TARGET,
            False
        )

    if method == "POST":

        assert mock.call_args.args[1:] == (
            TARGET,
        )


@pytest.mark.parametrize(
    "method,suffix,operation",
    OPERATIONS
)
def test_regular_user_denied(
    context,
    method,
    suffix,
    operation
):

    getattr(context, operation).side_effect = (
        AdminAccessDeniedError()
    )

    response = request(
        context,
        method,
        suffix
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "method,suffix,operation",
    [
        ("GET", "/access", "check_admin_access"),
        *OPERATIONS
    ]
)
def test_unauthenticated_request(
    context,
    method,
    suffix,
    operation
):

    context.app.dependency_overrides.clear()

    response = request(
        context,
        method,
        suffix
    )

    assert response.status_code == 401

    getattr(
        context,
        operation
    ).assert_not_called()


@pytest.mark.parametrize(
    "method,suffix,operation",
    OPERATIONS[-2:]
)
def test_missing_origin(
    context,
    method,
    suffix,
    operation
):

    response = request(
        context,
        method,
        suffix,
        trusted=False
    )

    assert response.status_code == 403

    getattr(
        context,
        operation
    ).assert_not_called()


@pytest.mark.parametrize(
    "method,suffix,operation",
    OPERATIONS[-2:]
)
def test_protected_target(
    context,
    method,
    suffix,
    operation
):

    getattr(
        context,
        operation
    ).return_value = None

    response = request(
        context,
        method,
        suffix
    )

    assert response.status_code == 404


def test_invalid_status_payload(context):

    response = context.client.patch(
        f"{BASE}/users/{TARGET}/status",
        headers={"Origin": ORIGIN},
        json={"active": "false"}
    )

    assert response.status_code == 422

    context.change_account_status.assert_not_called()


def test_admin_database_failure(context):

    context.get_summary.side_effect = (
        admin_service.AdminUnavailableError()
    )

    response = request(
        context,
        "GET",
        "/summary"
    )

    assert response.status_code == 503
