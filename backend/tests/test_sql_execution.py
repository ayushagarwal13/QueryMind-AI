import pytest

from dataclasses import replace
from unittest.mock import MagicMock

from sqlalchemy.exc import SQLAlchemyError

from app.schemas.query_decision import QueryDecision
from app.agents.decision_engine import make_query_decision
from app.services.sql_executor import execute_query

from tests.test_query_planning import (
    database_schema,
    linked_schema
)

from tests.test_query_decision import pipeline


@pytest.fixture
def execution_context(
    pipeline,
    database_schema,
    linked_schema
):

    understanding, planning, validation = pipeline

    decision = make_query_decision(
        understanding,
        planning,
        validation
    )

    return {
        "understanding": understanding,
        "planning": planning,
        "validation": validation,
        "decision": decision,
        "linked_schema": linked_schema,
        "database_schema": database_schema
    }


@pytest.fixture
def mock_database(monkeypatch):

    engine = MagicMock()

    connection = engine.begin.return_value\
        .__enter__.return_value

    identity = MagicMock()

    identity.one.return_value = (
        "querymind_reader", "on"
    )

    explain = MagicMock()

    explain.scalar_one.return_value = [
        {"Plan": {}}
    ]

    query_result = MagicMock()

    query_result.keys.return_value = [
        "city",
        "total_revenue"
    ]

    query_result.mappings.return_value\
        .fetchmany.return_value = [
            {
                "city": "Lucknow",
                "total_revenue": 50000
            }
        ]

    def execute(statement, parameters=None):

        sql = str(statement)

        if sql.startswith("SELECT current_user"):

            return identity

        if sql.startswith("EXPLAIN"):

            return explain

        if sql.startswith("SELECT"):

            return query_result

        return MagicMock()

    connection.execute.side_effect = execute

    monkeypatch.setattr(
        "app.services.sql_executor.get_reader_engine",
        lambda: engine
    )

    return engine, connection, identity, explain, query_result


def test_successful_execution(
    execution_context,
    mock_database
):

    result = execute_query(**execution_context)

    assert result.status == "executed"

    assert result.database_validation_passed

    assert result.row_count == 1

    assert result.rows[0]["city"] == "Lucknow"

    assert result.execution_time_ms >= 0


def test_rejected_decision(
    execution_context,
    mock_database
):

    execution_context["decision"] = QueryDecision(
        action="rejected",
        reason="Execution not approved."
    )

    result = execute_query(**execution_context)

    assert result.status == "rejected"

    mock_database[0].begin.assert_not_called()


def test_forged_execution_approval(
    execution_context,
    mock_database
):

    execution_context[
        "understanding"
    ].operation = "write"

    result = execute_query(**execution_context)

    assert result.status == "rejected"

    mock_database[0].begin.assert_not_called()


def test_modified_sql(
    execution_context,
    mock_database
):

    validation = execution_context["validation"]

    modified = replace(
        validation.generated_sql,
        sql="DELETE FROM public.customers"
    )

    execution_context["validation"] = replace(
        validation,
        generated_sql=modified
    )

    result = execute_query(**execution_context)

    assert result.status == "rejected"

    mock_database[0].begin.assert_not_called()


def test_modified_parameters(
    execution_context,
    mock_database
):

    validation = execution_context["validation"]

    modified = replace(
        validation.generated_sql,
        parameters={}
    )

    execution_context["validation"] = replace(
        validation,
        generated_sql=modified
    )

    result = execute_query(**execution_context)

    assert result.status == "rejected"

    mock_database[0].begin.assert_not_called()


def test_admin_connection_rejected(
    execution_context,
    mock_database
):

    identity = mock_database[2]

    identity.one.return_value = (
        "postgres", "on"
    )

    result = execute_query(**execution_context)

    assert result.status == "failed"

    assert not result.database_validation_passed


def test_read_write_transaction_rejected(
    execution_context,
    mock_database
):

    identity = mock_database[2]

    identity.one.return_value = (
        "querymind_reader", "off"
    )

    result = execute_query(**execution_context)

    assert result.status == "failed"

    assert not result.database_validation_passed


def test_explain_failure(
    execution_context,
    mock_database
):

    explain = mock_database[3]

    explain.scalar_one.side_effect = SQLAlchemyError(
        "Planning failed."
    )

    result = execute_query(**execution_context)

    assert result.status == "failed"

    assert not result.database_validation_passed


def test_unexpected_columns(
    execution_context,
    mock_database
):

    query_result = mock_database[4]

    query_result.keys.return_value = [
        "unexpected_column"
    ]

    result = execute_query(**execution_context)

    assert result.status == "failed"

    assert result.rows == []


def test_result_limit_exceeded(
    execution_context,
    mock_database
):

    query_result = mock_database[4]

    query_result.mappings.return_value\
        .fetchmany.return_value = [
            {
                "city": "Lucknow",
                "total_revenue": 50000
            }
            for _ in range(1001)
        ]

    result = execute_query(**execution_context)

    assert result.status == "failed"

    assert result.rows == []
