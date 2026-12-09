import pytest

from app.agents.rule_based_planner import (
    match_revenue_query,
    create_rule_based_plan
)

from app.schemas.query_understanding import (
    QueryUnderstanding
)


# =========================================
# TESTS 1-8: SUPPORTED QUERY VARIATIONS
# =========================================

@pytest.mark.parametrize(

    "question,year,limit,direction",

    [
        (
            "show top 5 cities by revenue in 2025",
            2025, 5, "desc"
        ),
        (
            "show me the top 5 cities by revenue in 2025",
            2025, 5, "desc"
        ),
        (
            "find the top 10 cities by revenue in 2024",
            2024, 10, "desc"
        ),
        (
            "list the top 3 cities by revenue in 2025",
            2025, 3, "desc"
        ),
        (
            "show the bottom 3 cities by revenue in 2025",
            2025, 3, "asc"
        ),
        (
            "rank cities by revenue in 2024",
            2024, None, "desc"
        ),
        (
            "show total revenue by city in 2025",
            2025, None, None
        ),
        (
            "please display total revenue by cities in 2024",
            2024, None, None
        )
    ]

)
def test_revenue_query_variations(
    question,
    year,
    limit,
    direction
):

    plan = match_revenue_query(question)

    assert plan is not None

    assert plan.base_table == "public.payments"

    assert plan.limit == limit

    # Verify selected columns.

    assert len(plan.selections) == 2

    city_selection = plan.selections[0]

    revenue_selection = plan.selections[1]

    assert city_selection.column == (
        "public.customers.city"
    )

    assert city_selection.alias == "city"

    assert city_selection.aggregation is None

    # Verify correct revenue aggregation.

    assert revenue_selection.column == (
        "public.payments.amount"
    )

    assert revenue_selection.aggregation == "sum"

    assert revenue_selection.alias == "total_revenue"

    # Verify grouping.

    assert plan.group_by == [
        "public.customers.city"
    ]

    # Verify all business-critical filters.

    actual_filters = {

        (condition.column, condition.operator):
            condition.values

        for condition in plan.filters

    }

    expected_filters = {

        ("public.payments.payment_status", "eq"):
            ["successful"],

        ("public.orders.order_date", "gte"):
            [f"{year:04d}-01-01"],

        ("public.orders.order_date", "lt"):
            [f"{year + 1:04d}-01-01"]

    }

    assert len(plan.filters) == 3

    assert actual_filters == expected_filters

    # Verify sorting.

    if direction is None:

        assert plan.order_by == []

    else:

        assert len(plan.order_by) == 1

        assert plan.order_by[0].alias == (
            "total_revenue"
        )

        assert plan.order_by[0].direction == (
            direction
        )


# =========================================
# TESTS 9-14: INVALID OR UNSUPPORTED INPUT
# =========================================

@pytest.mark.parametrize(

    "question",

    [
        "show top 0 cities by revenue in 2025",

        "show top 1001 cities by revenue in 2025",

        "show top 5 cities by revenue in 0000",

        "show top 5 cities by revenue in 9999",

        (
            "show top 5 cities by revenue in 2025 "
            "excluding lucknow"
        ),

        "show top 5 cities by population in 2025"
    ]

)
def test_unsupported_revenue_patterns(question):

    plan = match_revenue_query(question)

    assert plan is None


# =========================================
# TEST 15: ORIGINAL BUG REGRESSION
# =========================================

def test_original_revenue_planning_bug():

    understanding = QueryUnderstanding.model_validate({

        "original_query": (
            "  SHOW me the TOP 5 cities "
            "by revenue in 2025?  "
        ),

        "intent": "revenue_analysis",

        "entities": ["city"],

        "keywords": [
            "city",
            "revenue",
            "2025"
        ],

        "metrics": ["revenue"],

        "filters": {
            "year": "2025"
        },

        "aggregation": "sum",

        "group_by": ["city"],

        "sort_order": "desc",

        "limit": 5,

        "operation": "read",

        "requires_clarification": False,

        "clarification_question": None,

        "extraction_method": "python"

    })

    # Revenue rule does not require table metadata.
    # Full schema validation is tested separately.

    plan = create_rule_based_plan(
        understanding,
        None
    )

    assert plan is not None

    assert plan.limit == 5

    assert plan.selections[1].column == (
        "public.payments.amount"
    )

    assert plan.selections[1].aggregation == "sum"

    assert plan.order_by[0].direction == "desc"
