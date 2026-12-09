import json
import pytest

from app.schemas.query_understanding import QueryUnderstanding

from app.schemas.query_plan import (
    PlanDraft,
    SelectItem,
    FilterCondition
)

from app.agents.schema_linker import SchemaLinkResult

from app.agents.query_planner import (
    plan_query,
    finalize_plan
)

from app.agents.llm_planner import (
    plan_query_with_fallback
)


def make_foreign_key(column, target, target_column):

    return {
        "columns": [column],
        "referenced_schema": "public",
        "referenced_table": target,
        "referenced_columns": [target_column]
    }


def make_table(name, columns, foreign_keys=None):

    return {
        "table_name": name,
        "columns": [
            {
                "column_name": column,
                "data_type": data_type
            }
            for column, data_type in columns
        ],
        "foreign_keys": foreign_keys or []
    }


@pytest.fixture
def database_schema():

    return {
        "schema_name": "public",
        "tables": [

            make_table(
                "customers",
                [
                    ("customer_id", "INTEGER"),
                    ("customer_name", "VARCHAR"),
                    ("city", "VARCHAR")
                ]
            ),

            make_table(
                "orders",
                [
                    ("order_id", "INTEGER"),
                    ("customer_id", "INTEGER"),
                    ("order_date", "DATE")
                ],
                [
                    make_foreign_key(
                        "customer_id",
                        "customers",
                        "customer_id"
                    )
                ]
            ),

            make_table(
                "payments",
                [
                    ("order_id", "INTEGER"),
                    ("amount", "NUMERIC(12, 2)"),
                    ("payment_status", "VARCHAR")
                ],
                [
                    make_foreign_key(
                        "order_id",
                        "orders",
                        "order_id"
                    )
                ]
            ),

            make_table(
                "products",
                [
                    ("product_id", "INTEGER"),
                    ("product_name", "VARCHAR"),
                    ("unit_price", "NUMERIC(12, 2)"),
                    ("category", "VARCHAR")
                ]
            ),

            make_table(
                "order_items",
                [
                    ("order_id", "INTEGER"),
                    ("product_id", "INTEGER")
                ],
                [
                    make_foreign_key(
                        "order_id",
                        "orders",
                        "order_id"
                    ),
                    make_foreign_key(
                        "product_id",
                        "products",
                        "product_id"
                    )
                ]
            )
        ]
    }


@pytest.fixture
def linked_schema(database_schema):

    tables = {
        f"public.{table['table_name']}": table
        for table in database_schema["tables"]
    }

    return SchemaLinkResult(
        candidate_tables=list(tables),
        table_metadata=tables
    )


@pytest.fixture
def product_draft():

    return PlanDraft(
        base_table="public.products",
        selections=[
            SelectItem(
                column="public.products.product_name",
                alias="product_name"
            )
        ],
        filters=[
            FilterCondition(
                column="public.products.unit_price",
                operator="gt",
                values=[500]
            )
        ]
    )


def make_understanding(question):

    return QueryUnderstanding(
        original_query=question,
        operation="read"
    )


def unexpected_llm_call(*args, **kwargs):

    pytest.fail("Unexpected LLM call.")


def test_python_avoids_llm(
    database_schema, linked_schema, monkeypatch
):

    monkeypatch.setattr(
        "app.agents.llm_planner.generate_response",
        unexpected_llm_call
    )

    result = plan_query_with_fallback(
        make_understanding("Show customer names"),
        linked_schema,
        database_schema
    )

    assert result.status == "planned"
    assert result.plan.planning_method == "python"


def test_revenue_planning(
    database_schema, linked_schema
):

    result = plan_query(
        make_understanding(
            "Show top 5 cities by revenue in 2025"
        ),
        linked_schema,
        database_schema
    )

    assert result.status == "planned"
    assert result.plan.limit == 5
    assert len(result.plan.joins) == 2
    assert len(result.plan.filters) == 3

    assert set(result.plan.required_tables) == {
        "public.customers",
        "public.orders",
        "public.payments"
    }


def test_llm_fallback(
    database_schema,
    linked_schema,
    product_draft,
    monkeypatch
):

    response = {
        "status": "planned",
        "draft": product_draft.model_dump(),
        "reason": None
    }

    monkeypatch.setattr(
        "app.agents.llm_planner.generate_response",
        lambda *args, **kwargs: json.dumps(response)
    )

    result = plan_query_with_fallback(
        make_understanding(
            "Show products with price above 500"
        ),
        linked_schema,
        database_schema
    )

    assert result.status == "planned"
    assert result.plan.planning_method == "llm"
    assert result.plan.filters[0].values == [500]


def test_llm_schema_echo(
    database_schema, linked_schema, monkeypatch
):

    monkeypatch.setattr(
        "app.agents.llm_planner.generate_response",
        lambda *args, **kwargs: '{"properties": {}}'
    )

    result = plan_query_with_fallback(
        make_understanding("Show expensive products"),
        linked_schema,
        database_schema
    )

    assert result.status == "rejected"
    assert result.plan is None


def test_invalid_llm_json(
    database_schema, linked_schema, monkeypatch
):

    monkeypatch.setattr(
        "app.agents.llm_planner.generate_response",
        lambda *args, **kwargs: "Invalid JSON"
    )

    result = plan_query_with_fallback(
        make_understanding("Show expensive products"),
        linked_schema,
        database_schema
    )

    assert result.status == "rejected"


def test_unsupported_query(
    database_schema, linked_schema, monkeypatch
):

    response = {
        "status": "unsupported",
        "draft": None,
        "reason": "Window functions are unsupported."
    }

    monkeypatch.setattr(
        "app.agents.llm_planner.generate_response",
        lambda *args, **kwargs: json.dumps(response)
    )

    result = plan_query_with_fallback(
        make_understanding("Show running totals"),
        linked_schema,
        database_schema
    )

    assert result.status == "rejected"
    assert result.plan is None


def test_clarification(
    database_schema, linked_schema, monkeypatch
):

    monkeypatch.setattr(
        "app.agents.llm_planner.generate_response",
        unexpected_llm_call
    )

    understanding = QueryUnderstanding(
        original_query="Show top 5 cities",
        operation="read",
        requires_clarification=True,
        clarification_question="Rank by which metric?"
    )

    result = plan_query_with_fallback(
        understanding,
        linked_schema,
        database_schema
    )

    assert result.status == "clarification_required"


def test_write_rejection(
    database_schema, linked_schema, monkeypatch
):

    monkeypatch.setattr(
        "app.agents.llm_planner.generate_response",
        unexpected_llm_call
    )

    understanding = QueryUnderstanding(
        original_query="Delete all customers",
        operation="write"
    )

    result = plan_query_with_fallback(
        understanding,
        linked_schema,
        database_schema
    )

    assert result.status == "rejected"


def test_unknown_column(
    database_schema, linked_schema, product_draft
):

    product_draft.selections[0].column = (
        "public.products.unknown_column"
    )

    with pytest.raises(
        ValueError, match="Unknown column"
    ):

        finalize_plan(
            product_draft,
            linked_schema,
            database_schema
        )


def test_invalid_numeric_filter(
    database_schema, linked_schema, product_draft
):

    product_draft.filters[0].values = ["abc"]

    with pytest.raises(
        ValueError, match="Invalid numeric filter"
    ):

        finalize_plan(
            product_draft,
            linked_schema,
            database_schema
        )


def test_invalid_date_filter(
    database_schema, linked_schema
):

    draft = PlanDraft(
        base_table="public.orders",
        selections=[
            SelectItem(
                column="public.orders.order_id",
                alias="order_id"
            )
        ],
        filters=[
            FilterCondition(
                column="public.orders.order_date",
                operator="gte",
                values=["2025-15-40"]
            )
        ]
    )

    with pytest.raises(
        ValueError, match="Invalid date filter"
    ):

        finalize_plan(
            draft,
            linked_schema,
            database_schema
        )


def test_non_numeric_aggregation(
    database_schema, linked_schema
):

    draft = PlanDraft(
        base_table="public.customers",
        selections=[
            SelectItem(
                column="public.customers.city",
                aggregation="sum",
                alias="total_city"
            )
        ]
    )

    with pytest.raises(
        ValueError, match="Non-numeric aggregation"
    ):

        finalize_plan(
            draft,
            linked_schema,
            database_schema
        )


def test_unsafe_aggregation_join(
    database_schema, linked_schema
):

    draft = PlanDraft(
        base_table="public.payments",
        selections=[
            SelectItem(
                column="public.payments.amount",
                aggregation="sum",
                alias="revenue"
            ),
            SelectItem(
                column="public.products.category",
                alias="category"
            )
        ],
        group_by=["public.products.category"]
    )

    with pytest.raises(
        ValueError, match="Unsafe aggregation"
    ):

        finalize_plan(
            draft,
            linked_schema,
            database_schema
        )


def test_missing_group_by(
    database_schema, linked_schema
):

    draft = PlanDraft(
        base_table="public.payments",
        selections=[
            SelectItem(
                column="public.payments.amount",
                aggregation="sum",
                alias="revenue"
            ),
            SelectItem(
                column="public.customers.city",
                alias="city"
            )
        ]
    )

    with pytest.raises(
        ValueError, match="Missing GROUP BY"
    ):

        finalize_plan(
            draft,
            linked_schema,
            database_schema
        )
