from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from langgraph.graph import StateGraph, START, END

from app.agents.workflow_nodes import guarded_node

from app.agents.workflow_state import (
    WorkflowState,
    WorkflowInput
)

from app.agents.workflow_manager import workflow_manager

from app.api.routes.query import router

from app.llm.usage_tracker import record_llm_call


# =========================================
# TEST HELPERS
# =========================================

def record_successful_call(
    prompt_tokens=100,
    completion_tokens=50,
    elapsed_ms=100.0
):

    record_llm_call(

        elapsed_ms=elapsed_ms,

        succeeded=True,

        response_usage=SimpleNamespace(

            prompt_tokens=prompt_tokens,

            completion_tokens=completion_tokens,

            total_tokens=(
                prompt_tokens + completion_tokens
            )

        )

    )


def build_test_graph(
    understanding_function,
    planning_function
):

    builder = StateGraph(
        WorkflowState,
        input_schema=WorkflowInput
    )

    builder.add_node(
        "understanding",
        guarded_node(
            "understanding",
            understanding_function
        )
    )

    builder.add_node(
        "planning",
        guarded_node(
            "planning",
            planning_function
        )
    )

    builder.add_edge(
        START,
        "understanding"
    )

    builder.add_edge(
        "understanding",
        "planning"
    )

    builder.add_edge(
        "planning",
        END
    )

    return builder.compile()


# =========================================
# TEST 1 — LLM-FREE WORKFLOW NODE
# =========================================

def test_llm_free_node():

    node = guarded_node(

        "understanding",

        lambda state: {
            "status": "running"
        }

    )

    result = node({})

    usage = result["llm_usage_by_node"][
        "understanding"
    ]

    assert usage["attempted_calls"] == 0

    assert usage["successful_calls"] == 0

    assert usage["failed_calls"] == 0

    assert usage["total_tokens"] == 0

    assert usage["request_latency_ms"] == 0.0


# =========================================
# TEST 2 — MULTIPLE LANGGRAPH NODES
# =========================================

def test_usage_across_graph_nodes():

    def understanding(state):

        record_successful_call(
            prompt_tokens=100,
            completion_tokens=50
        )

        return {"status": "running"}

    def planning(state):

        record_successful_call(
            prompt_tokens=200,
            completion_tokens=100
        )

        return {"status": "running"}

    graph = build_test_graph(
        understanding,
        planning
    )

    result = graph.invoke({
        "question": "Test query"
    })

    usage = result["llm_usage_by_node"]

    assert result["trace"] == [
        "understanding",
        "planning"
    ]

    assert usage["understanding"][
        "attempted_calls"
    ] == 1

    assert usage["understanding"][
        "total_tokens"
    ] == 150

    assert usage["planning"][
        "attempted_calls"
    ] == 1

    assert usage["planning"][
        "total_tokens"
    ] == 300

    assert sum(
        metrics["total_tokens"]
        for metrics in usage.values()
    ) == 450


# =========================================
# TEST 3 — REPEATED NODE ACCUMULATION
# =========================================

def test_repeated_node_usage():

    def process(state):

        record_successful_call()

        return {"status": "running"}

    node = guarded_node(
        "planning",
        process
    )

    first_result = node({})

    second_result = node(first_result)

    first_usage = first_result[
        "llm_usage_by_node"
    ]["planning"]

    second_usage = second_result[
        "llm_usage_by_node"
    ]["planning"]

    assert first_usage["attempted_calls"] == 1

    assert first_usage["total_tokens"] == 150

    assert second_usage["attempted_calls"] == 2

    assert second_usage["successful_calls"] == 2

    assert second_usage["total_tokens"] == 300

    assert second_usage[
        "request_latency_ms"
    ] == 200.0


# =========================================
# TEST 4 — NODE FAILURE AFTER LLM USAGE
# =========================================

def test_usage_preserved_after_node_failure():

    def failing_node(state):

        record_successful_call()

        raise RuntimeError(
            "Sensitive internal information"
        )

    node = guarded_node(
        "understanding",
        failing_node
    )

    result = node({})

    usage = result["llm_usage_by_node"][
        "understanding"
    ]

    assert result["status"] == "failed"

    assert usage["attempted_calls"] == 1

    assert usage["successful_calls"] == 1

    assert usage["total_tokens"] == 150

    assert "Sensitive internal information" not in (
        str(result)
    )


# =========================================
# TEST 5 — PROVIDER FAILURE TRACKING
# =========================================

def test_failed_provider_call_preserved():

    def failing_node(state):

        record_llm_call(
            elapsed_ms=500.0,
            succeeded=False
        )

        raise RuntimeError(
            "Provider unavailable"
        )

    node = guarded_node(
        "planning",
        failing_node
    )

    result = node({})

    usage = result["llm_usage_by_node"][
        "planning"
    ]

    assert result["status"] == "failed"

    assert usage["attempted_calls"] == 1

    assert usage["successful_calls"] == 0

    assert usage["failed_calls"] == 1

    assert usage["request_latency_ms"] == 500.0


# =========================================
# TEST 6 — CONCURRENT GRAPH ISOLATION
# =========================================

def test_concurrent_graph_usage_isolation():

    barrier = Barrier(2)

    def understanding(state):

        barrier.wait(timeout=10)

        prompt_tokens = (

            100
            if state["question"] == "First query"
            else 500

        )

        record_successful_call(
            prompt_tokens=prompt_tokens,
            completion_tokens=50
        )

        return {"status": "running"}

    def planning(state):

        return {"status": "running"}

    graph = build_test_graph(
        understanding,
        planning
    )

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        first_future = executor.submit(

            graph.invoke,

            {"question": "First query"}

        )

        second_future = executor.submit(

            graph.invoke,

            {"question": "Second query"}

        )

        first_result = first_future.result()

        second_result = second_future.result()

    assert first_result["status"] == "running"

    assert second_result["status"] == "running"

    first_usage = first_result[
        "llm_usage_by_node"
    ]

    second_usage = second_result[
        "llm_usage_by_node"
    ]

    assert first_usage is not second_usage

    assert first_usage["understanding"][
        "total_tokens"
    ] == 150

    assert second_usage["understanding"][
        "total_tokens"
    ] == 550

    assert first_usage["planning"][
        "attempted_calls"
    ] == 0

    assert second_usage["planning"][
        "attempted_calls"
    ] == 0


# =========================================
# TEST 7 — INPUT STATE IMMUTABILITY
# =========================================

def test_existing_usage_state_not_modified():

    state = {

        "trace": ["understanding"],

        "llm_usage_by_node": {

            "understanding": {

                "attempted_calls": 1,

                "total_tokens": 150

            }

        }

    }

    def planning(state):

        record_successful_call()

        return {"status": "running"}

    node = guarded_node(
        "planning",
        planning
    )

    result = node(state)

    assert set(
        state["llm_usage_by_node"]
    ) == {"understanding"}

    assert set(
        result["llm_usage_by_node"]
    ) == {
        "understanding",
        "planning"
    }

    assert (
        state["llm_usage_by_node"]["understanding"]
        is not
        result["llm_usage_by_node"]["understanding"]
    )

    assert state["trace"] == ["understanding"]


# =========================================
# TEST 8 — INTERNAL METRICS NOT EXPOSED
# =========================================

def test_internal_usage_not_exposed_by_api(
    monkeypatch
):

    state = {

        "status": "rejected",

        "reason": "Write operations are not allowed.",

        "trace": ["understanding"],

        "node_latency_ms": {
            "understanding": 10.0
        },

        "llm_usage_by_node": {

            "understanding": {

                "attempted_calls": 1,

                "total_tokens": 150

            }

        }

    }

    mock_graph = SimpleNamespace(
        invoke=lambda _: state
    )

    monkeypatch.setattr(

        workflow_manager,

        "get_graph",

        lambda: mock_graph

    )

    app = FastAPI()

    app.include_router(router)

    with TestClient(app) as client:

        response = client.post(

            "/api/v1/query",

            json={
                "question": "Delete all customers"
            }

        )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "rejected"

    assert "llm_usage_by_node" not in data

    assert "node_latency_ms" not in data

    assert "total_tokens" not in data
