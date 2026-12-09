import pytest

from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import Mock
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app import main as main_module

from app.config import settings

from app.api.auth_dependencies import get_current_user

from app.agents.workflow_manager import workflow_manager
from app.agents.workflow_graph import NODE_SEQUENCE

from app.schemas.auth import UserProfile
from app.schemas.query_execution import QueryExecutionResult


@pytest.fixture
def api_context(monkeypatch):

    monkeypatch.setattr(
        main_module,
        "validate_reader_connection",
        Mock()
    )

    trusted_origin = "http://127.0.0.1:5173"

    monkeypatch.setattr(
        settings,
        "AUTH_ALLOWED_ORIGINS",
        [trusted_origin]
    )

    profile = UserProfile(
        id=uuid4(),
        name="Test Analyst",
        email="analyst@example.com",
        created_at=datetime.now(timezone.utc)
    )

    # Authentication is tested separately.
    # These tests focus on analytical API behaviour.

    previous_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_current_user] = (
        lambda: profile
    )

    graph = Mock()

    graph.invoke.return_value = {
        "status": "executed",

        "planning": SimpleNamespace(
            plan=SimpleNamespace(
                planning_method="python"
            )
        ),

        "generated_sql": SimpleNamespace(
            sql="SELECT COUNT(customer_id) FROM customers"
        ),

        "execution": QueryExecutionResult(
            status="executed",
            columns=["total_customers"],
            rows=[{"total_customers": 5000}],
            row_count=1,
            execution_time_ms=2.0,
            explain_time_ms=1.0,
            database_validation_passed=True
        ),

        "trace": NODE_SEQUENCE
    }

    get_graph = Mock(return_value=graph)

    monkeypatch.setattr(
        workflow_manager,
        "get_graph",
        get_graph
    )

    monkeypatch.setattr(
        workflow_manager,
        "get_status",
        lambda: {
            "initialized": True,
            "indexes": {
                "initialized": True,
                "keyword_documents": 29,
                "indexed_vectors": 29
            }
        }
    )

    try:

        with TestClient(
            app,
            headers={"Origin": trusted_origin}
        ) as client:

            yield client, graph, get_graph

    finally:

        app.dependency_overrides.clear()

        app.dependency_overrides.update(
            previous_overrides
        )


def test_health_endpoint(api_context):

    client, _, _ = api_context

    response = client.get("/health")

    assert response.status_code == 200


def test_workflow_status(api_context):

    client, _, _ = api_context

    response = client.get("/api/v1/status")

    assert response.status_code == 200

    assert response.json() == {
        "workflow_initialized": True,
        "indexes_initialized": True,
        "keyword_documents": 29,
        "indexed_vectors": 29
    }


def test_successful_query(api_context):

    client, graph, _ = api_context

    response = client.post(
        "/api/v1/query",
        json={"question": "Count customers"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "executed"

    assert data["planning_method"] == "python"

    assert data["result"]["rows"] == [
        {"total_customers": 5000}
    ]

    assert data["visited_nodes"] == NODE_SEQUENCE

    assert data["pipeline_latency_ms"] >= 0

    graph.invoke.assert_called_once_with({
        "question": "Count customers"
    })


def test_question_whitespace(api_context):

    client, graph, _ = api_context

    response = client.post(
        "/api/v1/query",
        json={"question": "  Count customers  "}
    )

    assert response.status_code == 200

    graph.invoke.assert_called_once_with({
        "question": "Count customers"
    })


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": None},
        {"question": 123},
        {"question": "a" * 1001},
        {"question": "Count customers", "extra": True}
    ]
)
def test_invalid_request(api_context, payload):

    client, graph, _ = api_context

    response = client.post(
        "/api/v1/query",
        json=payload
    )

    assert response.status_code == 422

    graph.invoke.assert_not_called()


@pytest.mark.parametrize(
    "status,reason",
    [
        (
            "clarification_required",
            "Which metric should be used?"
        ),
        (
            "review_required",
            "Query requires review."
        ),
        (
            "rejected",
            "Write operations are not allowed."
        )
    ]
)
def test_workflow_termination(
    api_context,
    status,
    reason
):

    client, graph, _ = api_context

    graph.invoke.return_value = {
        "status": status,
        "reason": reason,
        "trace": ["understanding"]
    }

    response = client.post(
        "/api/v1/query",
        json={"question": "Test question"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == status

    assert data["reason"] == reason

    assert data["result"] is None

    assert data["sql"] is None


def test_workflow_failure(api_context):

    client, graph, _ = api_context

    graph.invoke.return_value = {
        "status": "failed",
        "reason": "Internal database error."
    }

    response = client.post(
        "/api/v1/query",
        json={"question": "Count customers"}
    )

    assert response.status_code == 503

    assert response.json()["reason"] == (
        "Unable to complete the request."
    )


def test_unexpected_exception(api_context):

    client, graph, _ = api_context

    graph.invoke.side_effect = RuntimeError(
        "Internal service failure."
    )

    response = client.post(
        "/api/v1/query",
        json={"question": "Count customers"}
    )

    assert response.status_code == 503

    assert response.json()["status"] == "failed"

    assert response.json()["reason"] == (
        "Unable to complete the request."
    )


def test_decimal_and_date_serialization(api_context):

    client, graph, _ = api_context

    graph.invoke.return_value["execution"] = (
        QueryExecutionResult(
            status="executed",
            columns=["amount", "order_date"],
            rows=[
                {
                    "amount": Decimal("1250.75"),
                    "order_date": date(2025, 6, 15)
                }
            ],
            row_count=1,
            database_validation_passed=True
        )
    )

    response = client.post(
        "/api/v1/query",
        json={"question": "Show payment details"}
    )

    assert response.status_code == 200

    row = response.json()["result"]["rows"][0]

    assert Decimal(str(row["amount"])) == Decimal("1250.75")

    assert row["order_date"] == "2025-06-15"


def test_internal_state_not_exposed(api_context):

    client, graph, _ = api_context

    graph.invoke.return_value["linked_schema"] = {
        "internal_metadata": "private"
    }

    graph.invoke.return_value["retrieval"] = {
        "internal_documents": []
    }

    response = client.post(
        "/api/v1/query",
        json={"question": "Count customers"}
    )

    data = response.json()

    assert response.status_code == 200

    assert "linked_schema" not in data

    assert "retrieval" not in data

    assert "parameters" not in data


def test_startup_initialization(api_context):

    _, _, get_graph = api_context

    get_graph.assert_called_once()

    main_module.validate_reader_connection.assert_called_once()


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
