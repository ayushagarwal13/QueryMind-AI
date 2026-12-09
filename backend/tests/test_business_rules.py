import pytest

from app.schemas.query_plan import (
    PlanDraft,
    SelectItem,
    FilterCondition
)

from app.agents.business_rules import (
    normalize_product_listing
)


@pytest.fixture
def product_plan():

    return PlanDraft(
        base_table="public.products",
        selections=[
            SelectItem(
                column="public.products.unit_price",
                alias="unit_price"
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


def test_product_name_added(product_plan):

    result = normalize_product_listing(
        "Show products with price above 500",
        product_plan
    )

    assert [
        item.alias for item in result.selections
    ] == [
        "product_name",
        "unit_price"
    ]


def test_price_filter_preserved(product_plan):

    result = normalize_product_listing(
        "Show products with price above 500",
        product_plan
    )

    assert result.filters == product_plan.filters


def test_incorrect_price_rejected(product_plan):

    with pytest.raises(ValueError):

        normalize_product_listing(
            "Show products with price above 1000",
            product_plan
        )


def test_unrelated_query_unchanged(product_plan):

    result = normalize_product_listing(
        "Show product prices",
        product_plan
    )

    assert result == product_plan
