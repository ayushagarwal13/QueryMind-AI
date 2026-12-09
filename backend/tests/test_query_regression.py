import pytest
import httpx

from openai import APIError, APITimeoutError

from app.agents.query_understanding_engine import understand_query
from app.agents.query_extractor import extract_query_information
from app.agents.fallback_decider import decide_fallback
from app.agents.llm_extractor import extract_with_llm
from app.schemas.query_understanding import QueryUnderstanding

from app.agents.exceptions import (
    LLMTimeoutError,
    LLMServiceError,
    LLMResponseError,
    WriteOperationError
)


def test_sales_aggregation(monkeypatch):

    def unexpected_llm_call(query):
        pytest.fail("Sales ranking should use Python")

    monkeypatch.setattr(
        "app.agents.query_understanding_engine.extract_with_llm",
        unexpected_llm_call
    )

    result = understand_query(
        "Show top 10 products by sales"
    )

    assert result.metrics == ["sales"]
    assert result.aggregation == "sum"
    assert result.group_by == ["product"]
    assert result.limit == 10
    assert result.sort_order == "desc"
    assert result.extraction_method == "python"


@pytest.mark.parametrize(
    "query",
    [
        "Show customers from Lucknow",
        "Show customers in Delhi",
        "Show products with price above 500",
        "Show orders where status is completed",
        "Show customers who purchased electronics"
    ]
)
def test_unsupported_filter_routing(query):

    result = extract_query_information(query)

    decision = decide_fallback(result)

    assert decision.route == "llm"


def test_location_filter_preservation(monkeypatch):

    def mock_llm(query):

        return QueryUnderstanding(
            original_query=query,
            intent="data_retrieval",
            entities=["customer", "city"],
            filters={"city": ["Lucknow"]},
            operation="read",
            extraction_method="llm"
        )

    monkeypatch.setattr(
        "app.agents.query_understanding_engine.extract_with_llm",
        mock_llm
    )

    result = understand_query(
        "Show customers from Lucknow"
    )

    assert result.filters == {"city": ["Lucknow"]}
    assert result.extraction_method == "llm"


def test_llm_timeout(monkeypatch):

    def mock_timeout(**kwargs):

        raise APITimeoutError(
            request=httpx.Request(
                "POST",
                "https://example.com"
            )
        )

    monkeypatch.setattr(
        "app.agents.llm_extractor.generate_response",
        mock_timeout
    )

    with pytest.raises(LLMTimeoutError):

        extract_with_llm("Compare yearly revenue")


def test_llm_service_failure(monkeypatch):

    def mock_service_failure(**kwargs):

        raise APIError(
            message="Service unavailable",
            request=httpx.Request(
                "POST",
                "https://example.com"
            ),
            body=None
        )

    monkeypatch.setattr(
        "app.agents.llm_extractor.generate_response",
        mock_service_failure
    )

    with pytest.raises(LLMServiceError):

        extract_with_llm("Compare yearly revenue")


def test_truncated_llm_response(monkeypatch):

    def mock_truncated_response(**kwargs):

        raise ValueError("LLM response was truncated.")

    monkeypatch.setattr(
        "app.agents.llm_extractor.generate_response",
        mock_truncated_response
    )

    with pytest.raises(LLMResponseError):

        extract_with_llm("Compare yearly revenue")


def test_llm_detected_write_operation(monkeypatch):

    def mock_llm(query):

        return QueryUnderstanding(
            original_query=query,
            intent="data_modification",
            operation="write",
            extraction_method="llm"
        )

    monkeypatch.setattr(
        "app.agents.query_understanding_engine.extract_with_llm",
        mock_llm
    )

    with pytest.raises(WriteOperationError):

        understand_query(
            "Could you erase every customer record?"
        )


def test_unknown_operation(monkeypatch):

    def mock_llm(query):

        return QueryUnderstanding(
            original_query=query,
            operation="unknown",
            extraction_method="llm"
        )

    monkeypatch.setattr(
        "app.agents.query_understanding_engine.extract_with_llm",
        mock_llm
    )

    result = understand_query("Hello there")

    assert result.requires_clarification is True
    assert result.clarification_question is not None
