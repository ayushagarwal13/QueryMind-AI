from decimal import Decimal
from unittest.mock import Mock

import pytest

from app.agents.deterministic_extractor import (
    extract_deterministic_query
)

from app.agents.rule_based_planner import (
    create_rule_based_plan
)


# =========================================
# TESTS 1-5: SUPPORTED PRODUCT PRICE QUERIES
# =========================================

@pytest.mark.parametrize(
    "question,expected_price",
    [
        (
            "Show products with price above 500",
            "500"
        ),
        (
            "Find products with price above 1000",
            "1000"
        ),
        (
            "List products with a price above 499.99",
            "499.99"
        ),
        (
            "SHOW me the products with price above 0?",
            "0"
        ),
        (
            "Please display products with price above 250.50",
            "250.50"
        )
    ]
)
def test_product_price_plan(
    question,
    expected_price
):

    understanding = extract_deterministic_query(
        question
    )

    assert understanding is not None

    plan = create_rule_based_plan(
        understanding,
        Mock()
    )

    assert plan is not None

    assert plan.base_table == "public.products"

    assert len(plan.selections) == 2

    assert [
        item.column for item in plan.selections
    ] == [
        "public.products.product_name",
        "public.products.unit_price"
    ]

    assert [
        item.alias for item in plan.selections
    ] == [
        "product_name",
        "unit_price"
    ]

    assert all(
        item.aggregation is None
        for item in plan.selections
    )

    assert len(plan.filters) == 1

    price_filter = plan.filters[0]

    assert price_filter.column == (
        "public.products.unit_price"
    )

    assert price_filter.operator == "gt"

    assert len(price_filter.values) == 1

    assert Decimal(
        str(price_filter.values[0])
    ) == Decimal(expected_price)

    assert plan.group_by == []

    assert plan.order_by == []

    assert plan.limit is None


# =========================================
# TESTS 6-11: UNSUPPORTED QUERY PATTERNS
# =========================================

@pytest.mark.parametrize(
    "question",
    [
        "Show products with price below 500",

        "Show products with price above 500 and below 1000",

        "Show products with price above 500 in electronics",

        "Show products with price above -500",

        "Show products with price above 500.123",

        "Show products with price above 99999999999"
    ]
)
def test_unsupported_product_price_plan(
    question
):

    understanding = extract_deterministic_query(
        "Show products with price above 500"
    )

    assert understanding is not None

    modified_understanding = understanding.model_copy(
        update={
            "original_query": question
        }
    )

    plan = create_rule_based_plan(
        modified_understanding,
        Mock()
    )

    assert plan is None


# =========================================
# TESTS 12-22: INCONSISTENT UNDERSTANDING
# =========================================

@pytest.mark.parametrize(
    "changes",
    [
        {
            "extraction_method": "llm"
        },
        {
            "operation": "write"
        },
        {
            "intent": "revenue_analysis"
        },
        {
            "requires_clarification": True
        },
        {
            "filters": {
                "price": [">", "1000"]
            }
        },
        {
            "entities": ["customer"]
        },
        {
            "metrics": ["revenue"]
        },
        {
            "aggregation": "sum"
        },
        {
            "group_by": ["category"]
        },
        {
            "sort_order": "desc"
        },
        {
            "limit": 10
        }
    ]
)
def test_inconsistent_understanding_rejected(
    changes
):

    understanding = extract_deterministic_query(
        "Show products with price above 500"
    )

    assert understanding is not None

    modified_understanding = understanding.model_copy(
        update=changes
    )

    plan = create_rule_based_plan(
        modified_understanding,
        Mock()
    )

    assert plan is None
