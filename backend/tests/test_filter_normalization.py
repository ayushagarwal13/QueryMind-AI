import pytest

from pydantic import ValidationError

from app.schemas.query_understanding import (
    QueryUnderstanding
)


def test_numeric_list_filter():

    result = QueryUnderstanding.model_validate_json(
        '''
        {
            "original_query": "Show products above 500",
            "filters": {
                "price": [">", 500]
            }
        }
        '''
    )

    assert result.filters["price"] == [">", "500"]


def test_numeric_scalar_filter():

    result = QueryUnderstanding(
        original_query="Show products priced at 500",
        filters={"price": 500}
    )

    assert result.filters["price"] == "500"


def test_decimal_filter():

    result = QueryUnderstanding(
        original_query="Show products below 99.5",
        filters={"price": ["<", 99.5]}
    )

    assert result.filters["price"] == ["<", "99.5"]


def test_existing_string_filter():

    result = QueryUnderstanding(
        original_query="Show customers from Lucknow",
        filters={"city": ["Lucknow"]}
    )

    assert result.filters["city"] == ["Lucknow"]


def test_invalid_nested_filter():

    with pytest.raises(ValidationError):

        QueryUnderstanding(
            original_query="Show products",
            filters={"price": {"value": 500}}
        )
