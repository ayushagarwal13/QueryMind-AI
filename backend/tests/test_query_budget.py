from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient

from app.api import query_budget as budget

from app.api.auth_dependencies import (
    get_current_user,
    require_trusted_origin
)

from app.config import settings

from app.schemas.auth import UserProfile


ORIGIN = "http://127.0.0.1:5173"


@pytest.fixture
def context(monkeypatch):

    profile = UserProfile(
        id=uuid4(),
        name="Test User",
        email="test@example.com",
        created_at=datetime.now(timezone.utc)
    )

    limiter = Mock()

    execute = Mock(return_value={"status": "success"})

    monkeypatch.setattr(
        settings,
        "AUTH_ALLOWED_ORIGINS",
        [ORIGIN]
    )

    monkeypatch.setattr(
        budget.rate_limit_service,
        "enforce_rate_limit",
        limiter
    )

    app = FastAPI()

    @app.post(
        "/api/v1/query",
        dependencies=[
            Depends(require_trusted_origin),
            Depends(budget.enforce_query_budget)
        ]
    )
    def query():
        return execute()

    @app.get(
        "/api/v1/status",
        dependencies=[
            Depends(budget.enforce_query_budget)
        ]
    )
    def status():
        return {"status": "ready"}

    app.dependency_overrides[get_current_user] = (
        lambda: profile
    )

    with TestClient(app) as client:

        yield SimpleNamespace(
            app=app,
            client=client,
            profile=profile,
            limiter=limiter,
            execute=execute
        )


def test_allowed_query(context):

    response = context.client.post(
        "/api/v1/query",
        headers={"Origin": ORIGIN}
    )

    assert response.status_code == 200

    assert context.limiter.call_count == 3

    assert context.limiter.call_args_list[0].kwargs == {
        "scope": "query_user_hourly",
        "subject": str(context.profile.id),
        "max_requests": 20,
        "window_seconds": 3600
    }

    assert context.limiter.call_args_list[2].kwargs == {
        "scope": "query_platform_daily",
        "subject": "all_users",
        "max_requests": 100,
        "window_seconds": 86400
    }

    context.execute.assert_called_once()


@pytest.mark.parametrize("position", [0, 1, 2])
def test_exceeded_query_budget(context, position):

    error = (
        budget.rate_limit_service
        .RateLimitExceededError()
    )

    context.limiter.side_effect = (
        [None] * position + [error]
    )

    response = context.client.post(
        "/api/v1/query",
        headers={"Origin": ORIGIN}
    )

    assert response.status_code == 429

    context.execute.assert_not_called()


def test_rate_limiter_unavailable(context):

    context.limiter.side_effect = (
        budget.rate_limit_service
        .RateLimitUnavailableError()
    )

    response = context.client.post(
        "/api/v1/query",
        headers={"Origin": ORIGIN}
    )

    assert response.status_code == 503

    context.execute.assert_not_called()


def test_authentication_required(context):

    context.app.dependency_overrides.clear()

    response = context.client.post(
        "/api/v1/query",
        headers={"Origin": ORIGIN}
    )

    assert response.status_code == 401

    context.limiter.assert_not_called()

    context.execute.assert_not_called()


def test_origin_required(context):

    response = context.client.post(
        "/api/v1/query"
    )

    assert response.status_code == 403

    context.limiter.assert_not_called()


def test_status_does_not_consume_budget(context):

    response = context.client.get(
        "/api/v1/status"
    )

    assert response.status_code == 200

    context.limiter.assert_not_called()
