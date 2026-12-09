import pytest

from app.agents.query_understanding_engine import understand_query

from app.agents.exceptions import (
    InvalidQueryError,
    WriteOperationError,
    LLMResponseError
)

from app.agents.llm_extractor import extract_with_llm

from app.schemas.query_understanding import QueryUnderstanding


def test_revenue_ranking():

    result = understand_query(
        "Show top 5 cities by revenue in 2025"
    )

    assert result.intent == "revenue_analysis"
    assert result.metrics == ["revenue"]
    assert result.aggregation == "sum"
    assert result.group_by == ["city"]
    assert result.filters == {"year": "2025"}
    assert result.sort_order == "desc"
    assert result.limit == 5
    assert result.extraction_method == "python"


def test_customer_count():

    result = understand_query(
        "Count customers in each city"
    )

    assert result.intent == "count_analysis"
    assert result.aggregation == "count"
    assert result.group_by == ["city"]
    assert result.extraction_method == "python"


def test_ambiguous_ranking():

    result = understand_query(
        "Show top 5 cities"
    )

    assert result.requires_clarification is True
    assert result.clarification_question is not None


def test_complete_ranking():

    result = understand_query(
        "Show top 5 cities by revenue"
    )

    assert result.requires_clarification is False
    assert result.clarification_question is None


@pytest.mark.parametrize("query", ["", "   ", None, 123])
def test_invalid_query(query):

    with pytest.raises(InvalidQueryError):
        understand_query(query)


@pytest.mark.parametrize(
    "query",
    [
        "Delete all customers",
        "Drop orders",
        "Update customer records",
        "Truncate payments",
        "Insert new customers"
    ]
)
def test_write_operations(query):

    with pytest.raises(WriteOperationError):
        understand_query(query)


def test_llm_fallback(monkeypatch):

    def mock_llm(query):

        return QueryUnderstanding(
            original_query=query,
            intent="comparison_analysis",
            metrics=["revenue"],
            filters={"year": ["2024", "2025"]},
            aggregation="sum",
            group_by=["year"],
            sort_order="desc",
            operation="read",
            extraction_method="llm"
        )

    monkeypatch.setattr(
        "app.agents.query_understanding_engine.extract_with_llm",
        mock_llm
    )

    result = understand_query(
        "Compare revenue in 2024 and 2025"
    )

    assert result.extraction_method == "llm"
    assert result.filters["year"] == ["2024", "2025"]
    assert result.group_by == ["year"]
    assert result.sort_order is None


def test_invalid_llm_response(monkeypatch):

    monkeypatch.setattr(
        "app.agents.llm_extractor.generate_response",
        lambda **kwargs: "Invalid JSON response"
    )

    with pytest.raises(LLMResponseError):
        extract_with_llm("Compare yearly revenue")


def test_python_route_avoids_llm(monkeypatch):

    def unexpected_llm_call(query):

        pytest.fail("Python route should not call the LLM")

    monkeypatch.setattr(
        "app.agents.query_understanding_engine.extract_with_llm",
        unexpected_llm_call
    )

    result = understand_query(
        "Count customers in each city"
    )

    assert result.extraction_method == "python"
