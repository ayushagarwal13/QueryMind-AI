import pytest

from dataclasses import replace

from app.services.sql_builder import generate_sql

from app.security.sql_validator import (
    validate_and_repair_sql
)

from app.agents.query_planner import finalize_plan

from tests.test_query_planning import (
    database_schema,
    linked_schema,
    product_draft
)

from tests.test_sql_generation import (
    make_plan,
    revenue_plan
)


@pytest.fixture
def simple_plan(linked_schema, database_schema):

    return make_plan(
        "Show customer names",
        linked_schema,
        database_schema
    )


@pytest.fixture
def validate(linked_schema, database_schema):

    def run(generated, plan):

        return validate_and_repair_sql(
            generated,
            plan,
            linked_schema,
            database_schema
        )

    return run


def test_valid_simple_sql(
    simple_plan, database_schema, validate
):

    generated = generate_sql(
        simple_plan, database_schema
    )

    result = validate(generated, simple_plan)

    assert result.status == "validated"

    assert result.repair_attempts == 0


def test_valid_revenue_sql(
    revenue_plan, database_schema, validate
):

    generated = generate_sql(
        revenue_plan, database_schema
    )

    result = validate(generated, revenue_plan)

    assert result.status == "validated"

    assert result.generated_sql.sql == generated.sql


def test_missing_parameters(
    simple_plan, database_schema, validate
):

    generated = generate_sql(
        simple_plan, database_schema
    )

    incorrect = replace(
        generated,
        parameters={}
    )

    result = validate(incorrect, simple_plan)

    assert result.status == "repaired"

    assert result.repair_attempts == 1

    assert (
        result.generated_sql.parameters
        == generated.parameters
    )


def test_modified_parameter(
    simple_plan, database_schema, validate
):

    generated = generate_sql(
        simple_plan, database_schema
    )

    incorrect = replace(
        generated,
        parameters={"p0": 100000}
    )

    result = validate(incorrect, simple_plan)

    assert result.status == "repaired"

    assert result.generated_sql.parameters["p0"] == 1000


def test_incorrect_parameter_type(
    simple_plan, database_schema, validate
):

    generated = generate_sql(
        simple_plan, database_schema
    )

    incorrect = replace(
        generated,
        parameters={"p0": "1000"}
    )

    result = validate(incorrect, simple_plan)

    assert result.status == "repaired"

    assert type(
        result.generated_sql.parameters["p0"]
    ) is int


def test_incorrect_filter_operator(
    product_draft,
    linked_schema,
    database_schema,
    validate
):

    plan = finalize_plan(
        product_draft,
        linked_schema,
        database_schema
    )

    generated = generate_sql(
        plan, database_schema
    )

    incorrect = replace(
        generated,
        sql=generated.sql.replace(
            "> :p0", "< :p0"
        )
    )

    result = validate(incorrect, plan)

    assert result.status == "repaired"

    assert "> :p0" in result.generated_sql.sql

    assert result.repair_attempts == 1


def test_invalid_sql_syntax(
    simple_plan, database_schema, validate
):

    generated = generate_sql(
        simple_plan, database_schema
    )

    incorrect = replace(
        generated,
        sql="SELECT ("
    )

    result = validate(incorrect, simple_plan)

    assert result.status == "repaired"

    assert result.generated_sql.sql == generated.sql


@pytest.mark.parametrize(
    "unsafe_sql",
    [
        "DELETE FROM public.customers",

        "DROP TABLE public.customers",

        "UPDATE public.customers SET city = 'Delhi'",

        "SELECT 1; SELECT 2",

        "SELECT * INTO new_table FROM public.customers",

        "SELECT * FROM (SELECT 1) AS subquery",

        "WITH data AS (SELECT 1) SELECT * FROM data"
    ]
)
def test_unsafe_sql_rejection(
    unsafe_sql,
    simple_plan,
    database_schema,
    validate
):

    generated = generate_sql(
        simple_plan, database_schema
    )

    unsafe = replace(
        generated,
        sql=unsafe_sql
    )

    result = validate(unsafe, simple_plan)

    assert result.status == "rejected"

    assert result.generated_sql is None


def test_unexpected_function(
    simple_plan, database_schema, validate
):

    generated = generate_sql(
        simple_plan, database_schema
    )

    incorrect = replace(
        generated,
        sql="SELECT pg_sleep(10)"
    )

    result = validate(incorrect, simple_plan)

    assert result.status == "repaired"

    assert "pg_sleep" not in result.generated_sql.sql

    assert result.generated_sql.sql == generated.sql


def test_invalid_query_plan(
    simple_plan, database_schema, validate
):

    generated = generate_sql(
        simple_plan, database_schema
    )

    simple_plan.selections[0].column = (
        "public.customers.unknown_column"
    )

    result = validate(generated, simple_plan)

    assert result.status == "rejected"

    assert result.generated_sql is None


def test_modified_join_relationship(
    revenue_plan, database_schema, validate
):

    generated = generate_sql(
        revenue_plan, database_schema
    )

    revenue_plan.joins[0].target_columns = [
        "unknown_column"
    ]

    result = validate(generated, revenue_plan)

    assert result.status == "rejected"

    assert result.generated_sql is None
