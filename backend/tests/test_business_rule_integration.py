from app.schemas.query_understanding import QueryUnderstanding

from app.schemas.query_plan import LLMPlanningResponse

from app.agents.llm_planner import plan_query_with_fallback

from app.services.sql_builder import generate_sql

from tests.test_query_planning import (
    database_schema,
    linked_schema
)

from tests.test_business_rules import product_plan


def test_product_listing_integration(
    monkeypatch,
    product_plan,
    linked_schema,
    database_schema
):

    response = LLMPlanningResponse(
        status="planned",
        draft=product_plan
    )

    monkeypatch.setattr(
        "app.agents.llm_planner.generate_response",
        lambda *args, **kwargs: response.model_dump_json()
    )

    understanding = QueryUnderstanding(
        original_query="Show products with price above 500",
        operation="read"
    )

    result = plan_query_with_fallback(
        understanding,
        linked_schema,
        database_schema
    )

    assert result.status == "planned"

    assert [
        item.alias
        for item in result.plan.selections
    ] == [
        "product_name",
        "unit_price"
    ]

    generated = generate_sql(
        result.plan,
        database_schema
    )

    assert 'AS "product_name"' in generated.sql

    assert 'AS "unit_price"' in generated.sql


def test_incorrect_price_integration(
    monkeypatch,
    product_plan,
    linked_schema,
    database_schema
):

    response = LLMPlanningResponse(
        status="planned",
        draft=product_plan
    )

    monkeypatch.setattr(
        "app.agents.llm_planner.generate_response",
        lambda *args, **kwargs: response.model_dump_json()
    )

    understanding = QueryUnderstanding(
        original_query="Show products with price above 1000",
        operation="read"
    )

    result = plan_query_with_fallback(
        understanding,
        linked_schema,
        database_schema
    )

    assert result.status == "rejected"

    assert result.plan is None
