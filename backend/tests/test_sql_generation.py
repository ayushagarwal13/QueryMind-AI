import pytest

from datetime import date
from decimal import Decimal

from app.schemas.query_plan import (
    PlanDraft,
    SelectItem,
    FilterCondition
)

from app.agents.query_planner import (
    finalize_plan,
    plan_query
)

from app.schemas.query_understanding import (
    QueryUnderstanding
)

from app.services.sql_builder import generate_sql

# Reuse existing test fixtures

from tests.test_query_planning import (
    database_schema,
    linked_schema,
    product_draft
)


def make_plan(
    question,
    linked_schema,
    database_schema
):

    understanding = QueryUnderstanding(
        original_query=question,
        operation="read"
    )

    result = plan_query(
        understanding,
        linked_schema,
        database_schema
    )

    assert result.status == "planned"

    return result.plan


@pytest.fixture
def revenue_plan(
    linked_schema,
    database_schema
):

    return make_plan(
        "Show top 5 cities by revenue in 2025",
        linked_schema,
        database_schema
    )


def test_simple_select(
    linked_schema,
    database_schema
):

    plan = make_plan(
        "Show customer names",
        linked_schema,
        database_schema
    )

    result = generate_sql(plan, database_schema)

    assert result.sql.startswith("SELECT")

    assert '"public"."customers"."customer_name"' in result.sql

    assert 'FROM "public"."customers"' in result.sql

    assert "JOIN" not in result.sql

    assert result.parameters == {"p0": 1000}


def test_numeric_filter(
    product_draft,
    linked_schema,
    database_schema
):

    plan = finalize_plan(
        product_draft,
        linked_schema,
        database_schema
    )

    result = generate_sql(plan, database_schema)

    assert '"public"."products"."unit_price" > :p0' in result.sql

    assert result.parameters["p0"] == Decimal("500")


def test_in_operator(
    linked_schema,
    database_schema
):

    draft = PlanDraft(
        base_table="public.customers",

        selections=[
            SelectItem(
                column="public.customers.customer_name",
                alias="customer_name"
            )
        ],

        filters=[
            FilterCondition(
                column="public.customers.city",
                operator="in",
                values=["Lucknow", "Delhi"]
            )
        ]
    )

    plan = finalize_plan(
        draft,
        linked_schema,
        database_schema
    )

    result = generate_sql(plan, database_schema)

    assert "IN (:p0, :p1)" in result.sql

    assert result.parameters["p0"] == "Lucknow"

    assert result.parameters["p1"] == "Delhi"


def test_parameter_binding(
    linked_schema,
    database_schema
):

    untrusted_value = "Lucknow' OR '1'='1"

    draft = PlanDraft(
        base_table="public.customers",

        selections=[
            SelectItem(
                column="public.customers.customer_name",
                alias="customer_name"
            )
        ],

        filters=[
            FilterCondition(
                column="public.customers.city",
                operator="eq",
                values=[untrusted_value]
            )
        ]
    )

    plan = finalize_plan(
        draft,
        linked_schema,
        database_schema
    )

    result = generate_sql(plan, database_schema)

    assert untrusted_value not in result.sql

    assert result.parameters["p0"] == untrusted_value

    assert " = :p0" in result.sql


def test_revenue_sql(
    revenue_plan,
    database_schema
):

    result = generate_sql(
        revenue_plan,
        database_schema
    )

    assert 'SUM("public"."payments"."amount")' in result.sql

    assert result.sql.count("\nJOIN ") == 2

    assert 'GROUP BY "public"."customers"."city"' in result.sql

    assert 'ORDER BY "total_revenue" DESC' in result.sql

    assert result.parameters["p0"] == "successful"

    assert result.parameters["p1"] == date(2025, 1, 1)

    assert result.parameters["p2"] == date(2026, 1, 1)


def test_explicit_limit(
    revenue_plan,
    database_schema
):

    result = generate_sql(
        revenue_plan,
        database_schema
    )

    assert result.sql.endswith("LIMIT :p3")

    assert result.parameters["p3"] == 5


def test_reordered_joins(
    revenue_plan,
    database_schema
):

    original = generate_sql(
        revenue_plan,
        database_schema
    )

    revenue_plan.joins.reverse()

    reordered = generate_sql(
        revenue_plan,
        database_schema
    )

    assert original.sql == reordered.sql

    assert original.parameters == reordered.parameters


def test_missing_joins(
    revenue_plan,
    database_schema
):

    revenue_plan.joins = []

    with pytest.raises(
        ValueError,
        match="Required tables are not connected"
    ):

        generate_sql(revenue_plan, database_schema)


def test_unknown_column(
    linked_schema,
    database_schema
):

    plan = make_plan(
        "Show customer names",
        linked_schema,
        database_schema
    )

    plan.selections[0].column = (
        "public.customers.unknown_column"
    )

    with pytest.raises(
        ValueError,
        match="Unknown column"
    ):

        generate_sql(plan, database_schema)


def test_invalid_table(
    linked_schema,
    database_schema
):

    plan = make_plan(
        "Show customer names",
        linked_schema,
        database_schema
    )

    plan.required_tables.append(
        "public.unknown_table"
    )

    with pytest.raises(
        ValueError,
        match="Invalid required tables"
    ):

        generate_sql(plan, database_schema)


def test_invalid_join_columns(
    revenue_plan,
    database_schema
):

    revenue_plan.joins[0].source_columns = []

    with pytest.raises(
        ValueError,
        match="Invalid join columns"
    ):

        generate_sql(revenue_plan, database_schema)


def test_redundant_join(
    revenue_plan,
    database_schema
):

    revenue_plan.joins.append(
        revenue_plan.joins[0]
    )

    with pytest.raises(
        ValueError,
        match="Redundant join relationship"
    ):

        generate_sql(revenue_plan, database_schema)
