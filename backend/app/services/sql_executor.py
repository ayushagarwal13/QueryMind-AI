import logging
import time

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.readonly_connection import (
    get_reader_engine,
    READER_USERNAME
)

from app.schemas.query_understanding import QueryUnderstanding
from app.schemas.query_plan import PlanningResult
from app.schemas.query_decision import QueryDecision
from app.schemas.query_execution import QueryExecutionResult

from app.agents.schema_linker import SchemaLinkResult
from app.agents.decision_engine import make_query_decision

from app.security.sql_validator import (
    SQLValidationResult,
    validate_and_repair_sql
)

from app.services.sql_builder import MAX_RESULT_ROWS


logger = logging.getLogger(__name__)


def execute_query(
    understanding: QueryUnderstanding,
    planning: PlanningResult,
    validation: SQLValidationResult,
    decision: QueryDecision,
    linked_schema: SchemaLinkResult,
    database_schema: dict
) -> QueryExecutionResult:

    # 1. Check execution approval

    if decision.action != "execute":

        return QueryExecutionResult(
            status="rejected",
            reason=decision.reason
        )

    verified_decision = make_query_decision(
        understanding,
        planning,
        validation
    )

    if verified_decision.action != "execute":

        return QueryExecutionResult(
            status="rejected",
            reason=verified_decision.reason
        )

    # 2. Final SQL consistency check

    verified_sql = validate_and_repair_sql(
        validation.generated_sql,
        planning.plan,
        linked_schema,
        database_schema
    )

    if (
        verified_sql.status != "validated"
        or verified_sql.generated_sql is None
    ):

        return QueryExecutionResult(
            status="rejected",
            reason="Final SQL consistency check failed."
        )

    generated = verified_sql.generated_sql

    explain_time = 0.0

    execution_time = 0.0

    database_validated = False

    try:

        reader_engine = get_reader_engine()

        with reader_engine.begin() as connection:

            # 3. Configure transaction security

            connection.execute(
                text("SET TRANSACTION READ ONLY")
            )

            connection.execute(
                text(
                    "SET LOCAL statement_timeout = '5s'"
                )
            )

            connection.execute(
                text(
                    "SET LOCAL lock_timeout = '2s'"
                )
            )

            connection.execute(
                text(
                    "SET LOCAL search_path = pg_catalog"
                )
            )

            # 4. Verify database identity

            username, read_only = connection.execute(
                text(
                    "SELECT current_user, "
                    "current_setting('transaction_read_only')"
                )
            ).one()

            if (
                username != READER_USERNAME
                or read_only != "on"
            ):

                raise RuntimeError(
                    "Database security check failed."
                )

            # 5. PostgreSQL planning validation

            explain_start = time.perf_counter()

            connection.execute(
                text(
                    "EXPLAIN (FORMAT JSON) "
                    + generated.sql
                ),
                generated.parameters
            ).scalar_one()

            explain_time = (
                time.perf_counter() - explain_start
            ) * 1000

            database_validated = True

            # 6. Execute approved SQL

            execution_start = time.perf_counter()

            result = connection.execute(
                text(generated.sql),
                generated.parameters
            )

            columns = list(result.keys())

            expected_columns = [
                item.alias
                for item in planning.plan.selections
            ]

            if columns != expected_columns:

                raise RuntimeError(
                    "Unexpected result columns."
                )

            records = result.mappings().fetchmany(
                MAX_RESULT_ROWS + 1
            )

            if len(records) > MAX_RESULT_ROWS:

                raise RuntimeError(
                    "Maximum result limit exceeded."
                )

            rows = [
                dict(record)
                for record in records
            ]

            execution_time = (
                time.perf_counter() - execution_start
            ) * 1000

        logger.info(
            "Query executed successfully. "
            "Rows=%s Execution_ms=%.2f",
            len(rows),
            execution_time
        )

        return QueryExecutionResult(
            status="executed",
            columns=columns,
            rows=rows,
            row_count=len(rows),
            execution_time_ms=round(execution_time, 4),
            explain_time_ms=round(explain_time, 4),
            database_validation_passed=True
        )

    except (SQLAlchemyError, RuntimeError) as error:

        logger.warning(
            "Query execution failed. Error type: %s",
            type(error).__name__
        )

        return QueryExecutionResult(
            status="failed",
            reason="Database execution or security check failed.",
            database_validation_passed=database_validated,
            explain_time_ms=round(explain_time, 4)
        )
