from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from fastapi.testclient import TestClient

from app import main as main_module

from app.config import settings

from app.api.auth_dependencies import SESSION_COOKIE_NAME

from app.api.routes import schema_summary

from app.schemas.auth import UserProfile

from app.services import session_service

from app.security.session_security import (
    generate_session_token
)


TRUSTED_ORIGIN = "http://127.0.0.1:5173"

QUERY_URL = "/api/v1/query"

PROTECTED_ENDPOINTS = [
    ("POST", QUERY_URL),
    ("GET", "/api/v1/status"),
    ("GET", "/api/v1/schema-summary"),
    ("GET", "/api/v1/configuration")
]


@pytest.fixture
def authorization_context(monkeypatch):

    monkeypatch.setattr(
        main_module,
        "validate_reader_connection",
        Mock()
    )

    monkeypatch.setattr(
        settings,
        "AUTH_ALLOWED_ORIGINS",
        [TRUSTED_ORIGIN]
    )

    profile = UserProfile(
        id=uuid4(),
        name="Test Analyst",
        email="analyst@example.com",
        created_at=datetime.now(timezone.utc)
    )

    token = generate_session_token()

    authenticate = Mock(return_value=profile)

    monkeypatch.setattr(
        session_service,
        "authenticate_session",
        authenticate
    )

    graph = Mock()

    graph.invoke.return_value = {
        "status": "rejected",
        "reason": "Test workflow response.",
        "trace": ["understanding"]
    }

    monkeypatch.setattr(
        main_module.workflow_manager,
        "get_graph",
        Mock(return_value=graph)
    )

    get_status = Mock(
        return_value={
            "initialized": True,
            "indexes": {
                "initialized": True,
                "keyword_documents": 29,
                "indexed_vectors": 29
            }
        }
    )

    monkeypatch.setattr(
        main_module.workflow_manager,
        "get_status",
        get_status
    )

    get_snapshot = Mock(
        return_value=SimpleNamespace(
            database_schema={
                "schema_name": "public",
                "tables": []
            }
        )
    )

    monkeypatch.setattr(
        schema_summary.index_manager,
        "get_snapshot",
        get_snapshot
    )

    with TestClient(
        main_module.app,
        base_url="http://127.0.0.1:8000"
    ) as client:

        yield {
            "client": client,
            "profile": profile,
            "token": token,
            "authenticate": authenticate,
            "graph": graph,
            "get_status": get_status,
            "get_snapshot": get_snapshot
        }


def send_request(
    client,
    method,
    endpoint,
    origin=TRUSTED_ORIGIN
):

    headers = (
        {"Origin": origin}
        if origin is not None
        else {}
    )

    if method == "POST":

        return client.post(
            endpoint,
            json={"question": "Count customers"},
            headers=headers
        )

    return client.get(
        endpoint,
        headers=headers
    )


def set_session(context):

    context["client"].cookies.set(
        SESSION_COOKIE_NAME,
        context["token"]
    )


# TESTS 1-4 — MISSING AUTHENTICATION

@pytest.mark.parametrize(
    "method,endpoint",
    PROTECTED_ENDPOINTS
)
def test_missing_authentication(
    authorization_context,
    method,
    endpoint
):

    context = authorization_context

    response = send_request(
        context["client"],
        method,
        endpoint
    )

    assert response.status_code == 401

    assert response.json() == {
        "detail": "Authentication required."
    }

    assert response.headers["cache-control"] == "no-store"

    context["authenticate"].assert_not_called()

    context["graph"].invoke.assert_not_called()

    context["get_status"].assert_not_called()

    context["get_snapshot"].assert_not_called()


# TESTS 5-8 — INVALID OR REVOKED SESSION

@pytest.mark.parametrize(
    "method,endpoint",
    PROTECTED_ENDPOINTS
)
def test_invalid_session(
    authorization_context,
    method,
    endpoint
):

    context = authorization_context

    set_session(context)

    context["authenticate"].return_value = None

    response = send_request(
        context["client"],
        method,
        endpoint
    )

    assert response.status_code == 401

    context["authenticate"].assert_called_once_with(
        context["token"]
    )

    context["graph"].invoke.assert_not_called()

    context["get_status"].assert_not_called()

    context["get_snapshot"].assert_not_called()


# TESTS 9-12 — AUTHENTICATED ACCESS

@pytest.mark.parametrize(
    "method,endpoint",
    PROTECTED_ENDPOINTS
)
def test_authenticated_access(
    authorization_context,
    method,
    endpoint
):

    context = authorization_context

    set_session(context)

    response = send_request(
        context["client"],
        method,
        endpoint
    )

    assert response.status_code == 200

    assert response.headers["cache-control"] == "no-store"

    context["authenticate"].assert_called_once_with(
        context["token"]
    )

    if endpoint == QUERY_URL:

        context["graph"].invoke.assert_called_once_with({
            "question": "Count customers"
        })


# TESTS 13-16 — REJECT UNTRUSTED QUERY ORIGINS

@pytest.mark.parametrize(
    "origin",
    [
        None,
        "null",
        "https://evil.example",
        "http://127.0.0.1:5174"
    ]
)
def test_untrusted_query_origin(
    authorization_context,
    origin
):

    context = authorization_context

    set_session(context)

    response = send_request(
        context["client"],
        "POST",
        QUERY_URL,
        origin=origin
    )

    assert response.status_code == 403

    assert response.json() == {
        "detail": "Untrusted request origin."
    }

    context["graph"].invoke.assert_not_called()


# TEST 17 — AUTHENTICATION DATABASE UNAVAILABLE

def test_authentication_database_failure(
    authorization_context
):

    context = authorization_context

    set_session(context)

    context["authenticate"].side_effect = (
        session_service.SessionUnavailableError(
            "Private database information"
        )
    )

    response = send_request(
        context["client"],
        "POST",
        QUERY_URL
    )

    assert response.status_code == 503

    assert response.json() == {
        "detail": "Authentication is currently unavailable."
    }

    assert "Private" not in response.text

    context["graph"].invoke.assert_not_called()


# TEST 18 — HEALTH ENDPOINT REMAINS PUBLIC

def test_public_health_endpoint(
    authorization_context
):

    context = authorization_context

    response = context["client"].get("/health")

    assert response.status_code == 200

    context["authenticate"].assert_not_called()


import pytest


@pytest.fixture(autouse=True)
def isolate_query_history_storage(monkeypatch):

    from app.api import history_recording

    monkeypatch.setattr(
        history_recording,
        "decorate_query_response",
        lambda response, user_id: response
    )


@pytest.fixture(autouse=True)
def isolate_legacy_query_budget(monkeypatch):

    from app.api import query_budget

    monkeypatch.setattr(
        query_budget.rate_limit_service,
        "enforce_rate_limit",
        lambda *args, **kwargs: None
    )
