from types import SimpleNamespace

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.routes.query import router
from app.agents.workflow_manager import workflow_manager
from app.schemas.query_api import QueryResponse


QUERY_ENDPOINT = "/api/v1/query"


# =========================================
# TEST FIXTURES
# =========================================

@pytest.fixture
def client():

    app = FastAPI()

    app.include_router(router)

    with TestClient(app) as test_client:

        yield test_client


@pytest.fixture
def mock_workflow(monkeypatch):

    def configure_workflow(state):

        graph = SimpleNamespace(
            invoke=lambda _: state
        )

        monkeypatch.setattr(
            workflow_manager,
            "get_graph",
            lambda: graph
        )

    return configure_workflow


# =========================================
# SUCCESSFUL EXECUTION STATE
# =========================================

def build_successful_state(
    validation_status="validated",
    repair_attempts=0
):

    return {

        "status": "executed",

        "trace": [
            "understanding",
            "retrieval",
            "schema_linking",
            "planning",
            "generation",
            "validation",
            "decision",
            "execution"
        ],

        "planning": SimpleNamespace(

            plan=SimpleNamespace(
                planning_method="python"
            )

        ),

        "validation": SimpleNamespace(

            status=validation_status,

            repair_attempts=repair_attempts

        ),

        "generated_sql": SimpleNamespace(

            sql=(
                'SELECT COUNT(*) AS customer_count '
                'FROM "public"."customers"'
            )

        ),

        "execution": {

            "status": "executed",

            "columns": ["customer_count"],

            "rows": [
                {"customer_count": 10}
            ],

            "row_count": 1,

            "execution_time_ms": 2.5,

            "explain_time_ms": 1.2,

            "database_validation_passed": True

        }

    }


# =========================================
# TEST 1 — SUCCESSFUL SQL VALIDATION
# =========================================

def test_successful_validation(client, mock_workflow):

    mock_workflow(
        build_successful_state()
    )

    response = client.post(

        QUERY_ENDPOINT,

        json={"question": "Count customers"}

    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "executed"

    assert data["validation_status"] == "validated"

    assert data["repair_attempts"] == 0

    assert data["result"]["row_count"] == 1

    assert data["pipeline_latency_ms"] >= 0


# =========================================
# TEST 2 — SUCCESSFUL SQL REPAIR
# =========================================

def test_successful_sql_repair(client, mock_workflow):

    mock_workflow(

        build_successful_state(
            validation_status="repaired",
            repair_attempts=1
        )

    )

    response = client.post(

        QUERY_ENDPOINT,

        json={"question": "Count customers"}

    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "executed"

    assert data["validation_status"] == "repaired"

    assert data["repair_attempts"] == 1


# =========================================
# TEST 3 — SQL REJECTED BY VALIDATOR
# =========================================

def test_sql_validation_rejection(
    client,
    mock_workflow
):

    mock_workflow({

        "status": "rejected",

        "reason": "Unsafe SQL detected.",

        "trace": [
            "understanding",
            "retrieval",
            "schema_linking",
            "planning",
            "generation",
            "validation"
        ],

        "validation": SimpleNamespace(

            status="rejected",

            repair_attempts=0

        )

    })

    response = client.post(

        QUERY_ENDPOINT,

        json={"question": "Show customer information"}

    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "rejected"

    assert data["validation_status"] == "rejected"

    assert data["repair_attempts"] == 0

    assert data["result"] is None

    assert data["sql"] is None


# =========================================
# TEST 4 — UNSUCCESSFUL REPAIR
# =========================================

def test_unsuccessful_sql_repair(
    client,
    mock_workflow
):

    mock_workflow({

        "status": "rejected",

        "reason": "SQL repair unsuccessful.",

        "trace": ["validation"],

        "validation": SimpleNamespace(

            status="rejected",

            repair_attempts=1

        )

    })

    response = client.post(

        QUERY_ENDPOINT,

        json={"question": "Show customer information"}

    )

    assert response.status_code == 200

    data = response.json()

    assert data["validation_status"] == "rejected"

    assert data["repair_attempts"] == 1

    assert data["result"] is None


# =========================================
# TESTS 5–7 — EARLY WORKFLOW TERMINATION
# =========================================

@pytest.mark.parametrize(

    "question,status",

    [

        (
            "Delete all customers",
            "rejected"
        ),

        (
            "Show me the top 5 cities",
            "clarification_required"
        ),

        (
            "Show unsupported information",
            "review_required"
        )

    ]

)
def test_validation_not_reached(
    client,
    mock_workflow,
    question,
    status
):

    mock_workflow({

        "status": status,

        "reason": "Workflow stopped before validation.",

        "trace": ["understanding"]

    })

    response = client.post(

        QUERY_ENDPOINT,

        json={"question": question}

    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == status

    assert data["validation_status"] is None

    assert data["repair_attempts"] is None


# =========================================
# TEST 8 — VALIDATION PASSED, EXECUTION FAILED
# =========================================

def test_execution_failure_after_validation(
    client,
    mock_workflow
):

    mock_workflow({

        "status": "failed",

        "reason": "Internal database exception.",

        "trace": [
            "validation",
            "decision",
            "execution"
        ],

        "validation": SimpleNamespace(

            status="validated",

            repair_attempts=0

        )

    })

    response = client.post(

        QUERY_ENDPOINT,

        json={"question": "Count customers"}

    )

    assert response.status_code == 503

    data = response.json()

    assert data["status"] == "failed"

    assert data["validation_status"] == "validated"

    assert data["repair_attempts"] == 0

    assert data["result"] is None

    assert data["reason"] == (
        "Unable to complete the request."
    )


# =========================================
# TEST 9 — INVALID VALIDATION STATUS
# =========================================

def test_invalid_validation_status():

    with pytest.raises(ValidationError):

        QueryResponse(

            question="Count customers",

            status="executed",

            validation_status="unknown_status",

            repair_attempts=0

        )


# =========================================
# TEST 10 — NEGATIVE REPAIR ATTEMPTS
# =========================================

def test_negative_repair_attempts():

    with pytest.raises(ValidationError):

        QueryResponse(

            question="Count customers",

            status="executed",

            validation_status="validated",

            repair_attempts=-1

        )


# =========================================
# TEST 11 — BACKWARD COMPATIBILITY
# =========================================

def test_validation_fields_default_to_none():

    response = QueryResponse(

        question="Count customers",

        status="executed"

    )

    assert response.validation_status is None

    assert response.repair_attempts is None


# =========================================
# TEST 12 — WORKFLOW EXCEPTION
# =========================================

def test_workflow_exception(client, monkeypatch):

    def raise_exception():

        raise RuntimeError(
            "Simulated internal database error"
        )

    monkeypatch.setattr(

        workflow_manager,

        "get_graph",

        raise_exception

    )

    response = client.post(

        QUERY_ENDPOINT,

        json={"question": "Count customers"}

    )

    assert response.status_code == 503

    data = response.json()

    assert data["status"] == "failed"

    assert data["validation_status"] is None

    assert data["repair_attempts"] is None

    assert data["reason"] == (
        "Unable to complete the request."
    )

    assert "Simulated internal database error" not in (
        response.text
    )


# =========================================
# TEST 13 — INTERNAL VALIDATION DATA PROTECTION
# =========================================

def test_internal_validation_data_not_exposed(
    client,
    mock_workflow
):

    state = build_successful_state()

    state["validation"].internal_details = (
        "Internal validation information"
    )

    mock_workflow(state)

    response = client.post(

        QUERY_ENDPOINT,

        json={"question": "Count customers"}

    )

    assert response.status_code == 200

    data = response.json()

    assert "validation" not in data

    assert "internal_details" not in data

    assert "Internal validation information" not in (
        response.text
    )

    assert data["validation_status"] == "validated"

    assert data["repair_attempts"] == 0
