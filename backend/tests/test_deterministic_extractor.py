from unittest.mock import Mock

import pytest

from app.agents import query_understanding_engine

from app.agents.deterministic_extractor import (
    extract_deterministic_query
)

from app.agents.exceptions import WriteOperationError


# =========================================
# BLOCK REAL LLM CALLS DURING TESTS
# =========================================

@pytest.fixture
def blocked_llm(monkeypatch):

    mock = Mock(
        side_effect=RuntimeError(
            "Unexpected LLM request"
        )
    )

    monkeypatch.setattr(

        query_understanding_engine,

        "extract_with_llm",

        mock

    )

    return mock


# =========================================
# TESTS 1-3: REVENUE RANKING
# =========================================

@pytest.mark.parametrize(

    "question,year",

    [
        (
            "Rank cities by revenue in 2024",
            "2024"
        ),
        (
            "Rank the cities by revenue in 2025",
            "2025"
        ),
        (
            "Please rank cities by total revenue in 2026?",
            "2026"
        )
    ]

)
def test_revenue_ranking_without_llm(
    question,
    year,
    blocked_llm
):

    result = (
        query_understanding_engine.understand_query(
            question
        )
    )

    assert result.intent == "revenue_analysis"

    assert result.operation == "read"

    assert result.entities == ["city"]

    assert result.metrics == ["revenue"]

    assert result.filters == {
        "year": year
    }

    assert result.aggregation == "sum"

    assert result.group_by == ["city"]

    assert result.sort_order == "desc"

    assert result.limit is None

    assert result.extraction_method == "python"

    assert result.requires_clarification is False

    blocked_llm.assert_not_called()


# =========================================
# TESTS 4-7: PRODUCT PRICE FILTERS
# =========================================

@pytest.mark.parametrize(

    "question,price",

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
            "  SHOW me the products with price above 0? ",
            "0"
        )
    ]

)
def test_product_filter_without_llm(
    question,
    price,
    blocked_llm
):

    result = (
        query_understanding_engine.understand_query(
            question
        )
    )

    assert result.intent == "data_retrieval"

    assert result.operation == "read"

    assert result.entities == ["product"]

    assert result.filters == {
        "price": [">", price]
    }

    assert result.aggregation is None

    assert result.group_by == []

    assert result.limit is None

    assert result.extraction_method == "python"

    assert result.requires_clarification is False

    blocked_llm.assert_not_called()


# =========================================
# TESTS 8-14: UNSUPPORTED QUERY PATTERNS
# =========================================

@pytest.mark.parametrize(

    "question",

    [
        "Rank cities by revenue in 2024 and 2025",

        "Rank cities by revenue in 2024 excluding Lucknow",

        "Show products with price above 500 in electronics",

        "Show products with price above 500 and below 1000",

        "Show products with price above -500",

        "Show products with price above 500.123",

        "Show products with price above 99999999999"
    ]

)
def test_unsupported_patterns(question):

    result = extract_deterministic_query(
        question
    )

    assert result is None


# =========================================
# TEST 15: COMPLEX QUERY USES FALLBACK
# =========================================

def test_complex_query_uses_existing_fallback(
    blocked_llm
):

    question = (
        "Show products with price above 500 "
        "and below 1000"
    )

    with pytest.raises(
        RuntimeError,
        match="Unexpected LLM request"
    ):

        query_understanding_engine.understand_query(
            question
        )

    blocked_llm.assert_called_once_with(
        question
    )


# =========================================
# TEST 16: PRESERVE WRITE REJECTION
# =========================================

def test_write_operation_remains_rejected(
    blocked_llm
):

    with pytest.raises(WriteOperationError):

        query_understanding_engine.understand_query(
            "Delete all customers"
        )

    blocked_llm.assert_not_called()
