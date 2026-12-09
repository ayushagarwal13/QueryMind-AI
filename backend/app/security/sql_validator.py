from dataclasses import dataclass
from typing import Literal

import sqlglot

from sqlglot import exp
from sqlglot.errors import SqlglotError

from app.schemas.query_plan import (
    PlanDraft,
    QueryPlan
)

from app.agents.schema_linker import SchemaLinkResult
from app.agents.query_planner import finalize_plan

from app.services.sql_builder import (
    GeneratedSQL,
    generate_sql
)


@dataclass
class SQLValidationResult:

    status: Literal[
        "validated",
        "repaired",
        "rejected"
    ]

    generated_sql: GeneratedSQL | None = None

    reason: str | None = None

    repair_attempts: int = 0


def inspect_sql(sql: str):

    try:

        statements = sqlglot.parse(
            sql,
            read="postgres"
        )

    except SqlglotError:

        return "invalid", "SQL syntax validation failed."

    if len(statements) != 1:

        return "unsafe", "Multiple SQL statements are not allowed."

    tree = statements[0]

    if not isinstance(tree, exp.Select):

        return "unsafe", "Only SELECT statements are allowed."

    if (
        tree.args.get("into")
        or tree.args.get("locks")
        or tree.args.get("with")
        or tree.args.get("with_")
    ):

        return "unsafe", "Unsupported SELECT operation."

    for node in tree.find_all(exp.Select):

        if node is not tree:

            return "unsafe", "Subqueries are not supported."

    return "valid", None


def parameters_match(actual: dict, expected: dict):

    if actual.keys() != expected.keys():

        return False

    return all(
        type(actual[key]) is type(expected[key])
        and actual[key] == expected[key]
        for key in expected
    )


def validate_and_repair_sql(
    generated: GeneratedSQL,
    plan: QueryPlan,
    linked_schema: SchemaLinkResult,
    database_schema: dict
) -> SQLValidationResult:

    # Revalidate the query plan

    try:

        checked_plan = QueryPlan.model_validate(
            plan.model_dump()
        )

        draft = PlanDraft.model_validate(
            checked_plan.model_dump(
                exclude={
                    "required_tables",
                    "joins",
                    "planning_method"
                }
            )
        )

        verified_plan = finalize_plan(
            draft,
            linked_schema,
            database_schema,
            planning_method=checked_plan.planning_method
        )

        if verified_plan.model_dump() != checked_plan.model_dump():

            return SQLValidationResult(
                status="rejected",
                reason="Query plan does not match verified relationships."
            )

        expected = generate_sql(
            verified_plan,
            database_schema
        )

    except ValueError as error:

        return SQLValidationResult(
            status="rejected",
            reason=f"Invalid query plan: {error}"
        )

    # Inspect the original SQL

    state, reason = inspect_sql(generated.sql)

    if state == "unsafe":

        return SQLValidationResult(
            status="rejected",
            reason=reason
        )

    # Independently validate regenerated SQL

    expected_state, expected_reason = inspect_sql(
        expected.sql
    )

    if expected_state != "valid":

        return SQLValidationResult(
            status="rejected",
            reason=(
                "SQL regeneration failed validation: "
                f"{expected_reason}"
            ),
            repair_attempts=1
        )

    # Verify SQL and parameter consistency

    sql_matches = generated.sql == expected.sql

    values_match = parameters_match(
        generated.parameters,
        expected.parameters
    )

    if state == "valid" and sql_matches and values_match:

        return SQLValidationResult(
            status="validated",
            generated_sql=expected
        )

    # Return safely regenerated SQL

    return SQLValidationResult(
        status="repaired",
        generated_sql=expected,
        reason=(
            reason
            or "SQL or parameters differed from the validated plan."
        ),
        repair_attempts=1
    )
