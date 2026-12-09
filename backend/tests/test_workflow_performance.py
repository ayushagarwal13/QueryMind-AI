from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from app.agents import workflow_nodes


# =========================================
# TEST 1 — SUCCESSFUL NODE TIMING
# =========================================

def test_successful_node_timing(monkeypatch):

    clock = iter([10.0, 10.025])

    monkeypatch.setattr(
        workflow_nodes,
        "perf_counter",
        lambda: next(clock)
    )

    node = workflow_nodes.guarded_node(
        "understanding",
        lambda state: {"status": "running"}
    )

    result = node({})

    assert result["status"] == "running"

    assert result["trace"] == ["understanding"]

    assert result["node_latency_ms"][
        "understanding"
    ] == pytest.approx(25.0)


# =========================================
# TESTS 2-4 — EARLY TERMINATION TIMING
# =========================================

@pytest.mark.parametrize(
    "status",
    [
        "rejected",
        "clarification_required",
        "review_required"
    ]
)
def test_early_termination_timing(status):

    node = workflow_nodes.guarded_node(
        "understanding",
        lambda state: {"status": status}
    )

    result = node({})

    assert result["status"] == status

    assert result["trace"] == ["understanding"]

    assert result["node_latency_ms"][
        "understanding"
    ] >= 0


# =========================================
# TEST 5 — FAILED NODE TIMING
# =========================================

def test_failed_node_timing():

    def failing_function(state):

        raise RuntimeError(
            "Sensitive internal error"
        )

    node = workflow_nodes.guarded_node(
        "planning",
        failing_function
    )

    result = node({})

    assert result["status"] == "failed"

    assert result["reason"] == (
        "Workflow failed at planning."
    )

    assert result["trace"] == ["planning"]

    assert result["node_latency_ms"][
        "planning"
    ] >= 0

    assert "Sensitive internal error" not in (
        str(result)
    )


# =========================================
# TEST 6 — REPEATED NODE ACCUMULATION
# =========================================

def test_repeated_node_timing(monkeypatch):

    clock = iter([
        10.0,
        10.020,
        20.0,
        20.030
    ])

    monkeypatch.setattr(
        workflow_nodes,
        "perf_counter",
        lambda: next(clock)
    )

    node = workflow_nodes.guarded_node(
        "validation",
        lambda state: {"status": "running"}
    )

    first_result = node({})

    second_result = node(first_result)

    assert first_result["node_latency_ms"][
        "validation"
    ] == pytest.approx(20.0)

    assert second_result["node_latency_ms"][
        "validation"
    ] == pytest.approx(50.0)

    assert second_result["trace"] == [
        "validation",
        "validation"
    ]


# =========================================
# TEST 7 — CONCURRENT INVOCATION ISOLATION
# =========================================

def test_concurrent_node_timing_isolation():

    barrier = Barrier(2)

    def process_node(state):

        barrier.wait(timeout=5)

        return {"status": "running"}

    node = workflow_nodes.guarded_node(
        "planning",
        process_node
    )

    first_state = {
        "node_latency_ms": {
            "understanding": 10.0
        },
        "trace": ["understanding"]
    }

    second_state = {
        "node_latency_ms": {
            "retrieval": 20.0
        },
        "trace": ["retrieval"]
    }

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        first_future = executor.submit(
            node,
            first_state
        )

        second_future = executor.submit(
            node,
            second_state
        )

        first_result = first_future.result()

        second_result = second_future.result()

    assert first_result["status"] == "running"

    assert second_result["status"] == "running"

    assert set(
        first_result["node_latency_ms"]
    ) == {
        "understanding",
        "planning"
    }

    assert set(
        second_result["node_latency_ms"]
    ) == {
        "retrieval",
        "planning"
    }

    assert (
        first_result["node_latency_ms"]
        is not second_result["node_latency_ms"]
    )

    assert first_result["node_latency_ms"][
        "understanding"
    ] == 10.0

    assert second_result["node_latency_ms"][
        "retrieval"
    ] == 20.0


# =========================================
# TEST 8 — INPUT STATE NOT MODIFIED
# =========================================

def test_input_state_not_modified():

    state = {
        "trace": ["understanding"],
        "node_latency_ms": {
            "understanding": 12.5
        }
    }

    node = workflow_nodes.guarded_node(
        "retrieval",
        lambda state: {"status": "running"}
    )

    result = node(state)

    assert state["trace"] == [
        "understanding"
    ]

    assert state["node_latency_ms"] == {
        "understanding": 12.5
    }

    assert result["trace"] == [
        "understanding",
        "retrieval"
    ]

    assert result["node_latency_ms"][
        "understanding"
    ] == 12.5

    assert result["node_latency_ms"][
        "retrieval"
    ] >= 0
