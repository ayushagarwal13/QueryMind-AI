import pytest

from unittest.mock import Mock

from app.agents import workflow_nodes

from app.agents.workflow_graph import (
    build_workflow,
    NODE_SEQUENCE
)

from app.agents.schema_linker import SchemaLinkResult

from app.schemas.query_plan import PlanningResult

from app.schemas.query_execution import QueryExecutionResult

from app.rag.hybrid_retriever import HybridRetrievalResult

from app.security.sql_validator import SQLValidationResult

from tests.test_query_planning import (
    database_schema,
    linked_schema
)

from tests.test_query_decision import pipeline


@pytest.fixture
def graph_context(
    monkeypatch,
    pipeline,
    database_schema,
    linked_schema
):

    understanding, planning, validation = pipeline

    understand = Mock(
        return_value=understanding
    )

    retrieval = Mock()

    retrieval.retrieve.return_value = (
        HybridRetrievalResult(
            query_understanding=understanding,
            status="retrieved"
        )
    )

    linking = Mock(
        return_value=linked_schema
    )

    planner = Mock(
        return_value=planning
    )

    validator = Mock(
        return_value=validation
    )

    executor = Mock(
        return_value=QueryExecutionResult(
            status="executed",
            columns=["city", "total_revenue"],
            rows=[
                {
                    "city": "Lucknow",
                    "total_revenue": 50000
                }
            ],
            row_count=1,
            database_validation_passed=True
        )
    )

    monkeypatch.setattr(
        workflow_nodes,
        "understand_query",
        understand
    )

    monkeypatch.setattr(
        workflow_nodes,
        "link_schema",
        linking
    )

    monkeypatch.setattr(
        workflow_nodes,
        "plan_query_with_fallback",
        planner
    )

    monkeypatch.setattr(
        workflow_nodes,
        "validate_and_repair_sql",
        validator
    )

    monkeypatch.setattr(
        workflow_nodes,
        "execute_query",
        executor
    )

    graph = build_workflow(
        database_schema,
        retrieval
    )

    return {
        "graph": graph,
        "understanding": understanding,
        "understand": understand,
        "retrieval": retrieval,
        "linking": linking,
        "planner": planner,
        "validator": validator,
        "executor": executor
    }


def invoke(context):

    return context["graph"].invoke({
        "question": "Show top 5 cities by revenue in 2025"
    })


def test_successful_workflow(graph_context):

    result = invoke(graph_context)

    assert result["status"] == "executed"

    assert result["trace"] == NODE_SEQUENCE

    assert result["execution"].row_count == 1

    graph_context[
        "executor"
    ].assert_called_once()


def test_state_isolation(graph_context):

    first = invoke(graph_context)

    graph_context["understand"].return_value = (
        graph_context["understanding"].model_copy(
            update={"operation": "write"}
        )
    )

    second = invoke(graph_context)

    assert first["status"] == "executed"

    assert second["status"] == "rejected"

    assert second["trace"] == ["understanding"]

    assert "execution" not in second

    assert "planning" not in second

    graph_context[
        "executor"
    ].assert_called_once()


def test_write_operation_stops_workflow(graph_context):

    graph_context["understand"].return_value = (
        graph_context["understanding"].model_copy(
            update={"operation": "write"}
        )
    )

    result = invoke(graph_context)

    assert result["status"] == "rejected"

    assert result["trace"] == ["understanding"]

    graph_context[
        "retrieval"
    ].retrieve.assert_not_called()

    graph_context[
        "executor"
    ].assert_not_called()


def test_clarification_stops_workflow(graph_context):

    graph_context["understand"].return_value = (
        graph_context["understanding"].model_copy(
            update={
                "requires_clarification": True,
                "clarification_question": "Which metric?"
            }
        )
    )

    result = invoke(graph_context)

    assert result["status"] == "clarification_required"

    assert result["reason"] == "Which metric?"

    assert result["trace"] == ["understanding"]

    graph_context[
        "executor"
    ].assert_not_called()


def test_retrieval_failure(graph_context):

    graph_context[
        "retrieval"
    ].retrieve.return_value = HybridRetrievalResult(
        query_understanding=graph_context["understanding"],
        status="no_results"
    )

    result = invoke(graph_context)

    assert result["status"] == "review_required"

    assert result["trace"] == NODE_SEQUENCE[:2]

    graph_context[
        "linking"
    ].assert_not_called()

    graph_context[
        "executor"
    ].assert_not_called()


def test_empty_schema_linking(graph_context):

    graph_context[
        "linking"
    ].return_value = SchemaLinkResult()

    result = invoke(graph_context)

    assert result["status"] == "review_required"

    assert result["trace"] == NODE_SEQUENCE[:3]

    graph_context[
        "planner"
    ].assert_not_called()

    graph_context[
        "executor"
    ].assert_not_called()


@pytest.mark.parametrize(
    "planning_status, expected_status",
    [
        (
            "clarification_required",
            "clarification_required"
        ),
        (
            "fallback_required",
            "review_required"
        ),
        (
            "rejected",
            "rejected"
        )
    ]
)
def test_planning_termination(
    graph_context,
    planning_status,
    expected_status
):

    graph_context[
        "planner"
    ].return_value = PlanningResult(
        status=planning_status,
        reason="Planning stopped."
    )

    result = invoke(graph_context)

    assert result["status"] == expected_status

    assert result["trace"] == NODE_SEQUENCE[:4]

    graph_context[
        "validator"
    ].assert_not_called()

    graph_context[
        "executor"
    ].assert_not_called()


def test_validation_rejection(graph_context):

    graph_context[
        "validator"
    ].return_value = SQLValidationResult(
        status="rejected",
        reason="Unsafe SQL."
    )

    result = invoke(graph_context)

    assert result["status"] == "rejected"

    assert result["trace"] == NODE_SEQUENCE[:6]

    assert "decision" not in result

    graph_context[
        "executor"
    ].assert_not_called()


def test_decision_review(graph_context):

    graph_context["understand"].return_value = (
        graph_context["understanding"].model_copy(
            update={"limit": 10}
        )
    )

    result = invoke(graph_context)

    assert result["status"] == "review_required"

    assert result["trace"] == NODE_SEQUENCE[:7]

    graph_context[
        "executor"
    ].assert_not_called()


def test_unexpected_node_exception(graph_context):

    graph_context[
        "retrieval"
    ].retrieve.side_effect = RuntimeError(
        "Retrieval service failed."
    )

    result = invoke(graph_context)

    assert result["status"] == "failed"

    assert result["trace"] == NODE_SEQUENCE[:2]

    assert result["reason"] == (
        "Workflow failed at retrieval."
    )

    graph_context[
        "executor"
    ].assert_not_called()


def test_database_execution_failure(graph_context):

    graph_context[
        "executor"
    ].return_value = QueryExecutionResult(
        status="failed",
        reason="Database unavailable."
    )

    result = invoke(graph_context)

    assert result["status"] == "failed"

    assert result["trace"] == NODE_SEQUENCE

    assert result["reason"] == "Database unavailable."
