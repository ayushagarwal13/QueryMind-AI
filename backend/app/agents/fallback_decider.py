import re

from typing import Literal

from pydantic import BaseModel

from app.schemas.query_understanding import QueryUnderstanding


class FallbackDecision(BaseModel):

    route: Literal["python", "llm", "reject"]

    reason: str


def decide_fallback(
    result: QueryUnderstanding
) -> FallbackDecision:

    query = result.original_query.lower()

    if result.operation == "write":

        return FallbackDecision(
            route="reject",
            reason="Write operations are not allowed."
        )

    if result.operation == "unknown" or result.intent == "unknown":

        return FallbackDecision(
            route="llm",
            reason="Operation or intent could not be identified."
        )

    if not result.entities:

        return FallbackDecision(
            route="llm",
            reason="No recognized business entities."
        )

    if result.intent in (
        "comparison_analysis",
        "trend_analysis"
    ):

        return FallbackDecision(
            route="llm",
            reason="Complex analytical intent detected."
        )

    complex_pattern = (
        r"\b(not|except|excluding|without|between|"
        r"previous|last|next|quarter|quarters|"
        r"percent|percentage|compared|relative)\b"
    )

    if re.search(complex_pattern, query):

        return FallbackDecision(
            route="llm",
            reason="Complex language pattern detected."
        )

    # Detect conditions not supported by Python extraction

    filter_pattern = (
        r"\b(from|where|with|having|whose|who|"
        r"above|below|greater|less|under|over|"
        r"before|after|during|since|until|"
        r"equal|equals|containing)\b"
    )

    if re.search(filter_pattern, query):

        return FallbackDecision(
            route="llm",
            reason="Potential unsupported filter detected."
        )

    # Allow supported year and grouping expressions

    remaining_query = re.sub(
        r"\bin\s+(?:19|20)\d{2}\b",
        "",
        query
    )

    remaining_query = re.sub(
        r"\bin\s+each\s+(city|region|category|"
        r"product|customer|year|month)\b",
        "",
        remaining_query
    )

    if re.search(r"\bin\b", remaining_query):

        return FallbackDecision(
            route="llm",
            reason="Potential unrecognized filter detected."
        )

    years = re.findall(
        r"\b(?:19|20)\d{2}\b",
        query
    )

    if len(set(years)) > 1:

        return FallbackDecision(
            route="llm",
            reason="Multiple years detected."
        )

    if len(result.metrics) > 1:

        return FallbackDecision(
            route="llm",
            reason="Multiple analytical metrics detected."
        )

    if result.intent in (
        "revenue_analysis",
        "count_analysis",
        "average_analysis",
        "aggregation_analysis"
    ) and result.aggregation is None:

        return FallbackDecision(
            route="llm",
            reason="Aggregation could not be identified."
        )

    return FallbackDecision(
        route="python",
        reason="Basic extraction rules satisfied."
    )
