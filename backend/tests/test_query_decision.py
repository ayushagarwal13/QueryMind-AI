import pytest

from dataclasses import replace

from app.schemas.query_understanding import QueryUnderstanding
from app.schemas.query_plan import PlanningResult

from app.agents.query_planner import plan_query
from app.agents.decision_engine import make_query_decision

from app.services.sql_builder import generate_sql

from app.security.sql_validator import (
    SQLValidationResult,
    validate_and_repair_sql
)

from tests.test_query_planning import (
    database_schema,
    linked_schema
)


@pytest.fixture
def pipeline(database_schema, linked_schema):

    understanding = QueryUnderstanding(
        original_query="Show top 5 cities by revenue in 2025",
        operation="read",
        aggregation="sum",
        sort_order="desc",
        limit=5
    )

    planning = plan_query(
        understanding,
        linked_schema,
        database_schema
    )

    assert planning.status == "planned"

    generated = generate_sql(
        planning.plan,
        database_schema
    )

    validation = validate_and_repair_sql(
        generated,
        planning.plan,
        linked_schema,
        database_schema
    )

    assert validation.status == "validated"

    return understanding, planning, validation


def test_execute_decision(pipeline):

    understanding, planning, validation = pipeline

    result = make_query_decision(
        understanding, planning, validation
    )

    assert result.action == "execute"

    assert "Requested limit verified." in result.evidence

    assert "Requested sorting verified." in result.evidence

    assert "Requested aggregation verified." in result.evidence


def test_repaired_sql(pipeline):

    understanding, planning, validation = pipeline

    validation = replace(
        validation,
        status="repaired",
        repair_attempts=1
    )

    result = make_query_decision(
        understanding, planning, validation
    )

    assert result.action == "execute"


def test_write_rejection():

    understanding = QueryUnderstanding(
        original_query="Delete all customers",
        operation="write"
    )

    result = make_query_decision(understanding)

    assert result.action == "rejected"


def test_unknown_operation():

    understanding = QueryUnderstanding(
        original_query="Customer information",
        operation="unknown"
    )

    result = make_query_decision(understanding)

    assert result.action == "rejected"


def test_clarification():

    understanding = QueryUnderstanding(
        original_query="Show top 5 cities",
        operation="read",
        requires_clarification=True,
        clarification_question="Rank by which metric?"
    )

    result = make_query_decision(understanding)

    assert result.action == "clarification_required"

    assert result.reason == "Rank by which metric?"


def test_missing_plan(pipeline):

    understanding, _, _ = pipeline

    result = make_query_decision(understanding)

    assert result.action == "rejected"


def test_planning_clarification(pipeline):

    understanding, _, _ = pipeline

    planning = PlanningResult(
        status="clarification_required",
        reason="Please specify the year."
    )

    result = make_query_decision(
        understanding, planning
    )

    assert result.action == "clarification_required"


def test_planning_fallback(pipeline):

    understanding, _, _ = pipeline

    planning = PlanningResult(
        status="fallback_required"
    )

    result = make_query_decision(
        understanding, planning
    )

    assert result.action == "review_required"


def test_rejected_plan(pipeline):

    understanding, _, _ = pipeline

    planning = PlanningResult(
        status="rejected"
    )

    result = make_query_decision(
        understanding, planning
    )

    assert result.action == "rejected"


def test_missing_validation(pipeline):

    understanding, planning, _ = pipeline

    result = make_query_decision(
        understanding, planning
    )

    assert result.action == "rejected"


def test_failed_validation(pipeline):

    understanding, planning, _ = pipeline

    validation = SQLValidationResult(
        status="rejected",
        reason="Unsafe SQL."
    )

    result = make_query_decision(
        understanding, planning, validation
    )

    assert result.action == "rejected"


def test_missing_generated_sql(pipeline):

    understanding, planning, validation = pipeline

    validation = replace(
        validation,
        generated_sql=None
    )

    result = make_query_decision(
        understanding, planning, validation
    )

    assert result.action == "rejected"


def test_invalid_repair_attempts(pipeline):

    understanding, planning, validation = pipeline

    validation = replace(
        validation,
        status="repaired",
        repair_attempts=2
    )

    result = make_query_decision(
        understanding, planning, validation
    )

    assert result.action == "rejected"


def test_limit_mismatch(pipeline):

    understanding, planning, validation = pipeline

    understanding.limit = 10

    result = make_query_decision(
        understanding, planning, validation
    )

    assert result.action == "review_required"

    assert "limit" in result.reason


def test_sorting_mismatch(pipeline):

    understanding, planning, validation = pipeline

    understanding.sort_order = "asc"

    result = make_query_decision(
        understanding, planning, validation
    )

    assert result.action == "review_required"

    assert "sorting" in result.reason


def test_aggregation_mismatch(pipeline):

    understanding, planning, validation = pipeline

    understanding.aggregation = "avg"

    result = make_query_decision(
        understanding, planning, validation
    )

    assert result.action == "review_required"

    assert "aggregation" in result.reason
