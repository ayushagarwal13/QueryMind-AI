import re

from app.agents.query_preprocessor import preprocess_query

from app.agents.intent_detector import (
    detect_intent,
    detect_operation
)

from app.agents.entity_extractor import (
    extract_entities,
    extract_metrics,
    extract_keywords,
    extract_aggregation
)

from app.schemas.query_understanding import QueryUnderstanding


def extract_limit(query: str) -> int | None:

    match = re.search(
        r"\b(?:top|bottom|first|limit)\s+([1-9]\d*)\b",
        query
    )

    if match:
        return int(match.group(1))

    return None


def extract_year(query: str) -> str | None:

    years = re.findall(r"\b(?:19|20)\d{2}\b", query)

    if len(years) == 1:
        return years[0]

    return None


def extract_sort_order(query: str) -> str | None:

    descending = re.search(
        r"\b(top|highest|largest|descending)\b",
        query
    )

    ascending = re.search(
        r"\b(bottom|lowest|smallest|ascending)\b",
        query
    )

    if descending and not ascending:
        return "desc"

    if ascending and not descending:
        return "asc"

    return None


def extract_group_by(query: str) -> list[str]:

    dimensions = {
        "city": r"city|cities",
        "region": r"region|regions",
        "category": r"category|categories",
        "product": r"product|products",
        "customer": r"customer|customers",
        "year": r"year|years",
        "month": r"month|months"
    }

    group_by = []

    for dimension, pattern in dimensions.items():

        explicit_grouping = re.search(
            rf"\b(?:by|per|each|across)\s+(?:{pattern})\b",
            query
        )

        ranking_grouping = re.search(
            rf"\b(?:top|bottom)\s+\d+\s+(?:{pattern})\b",
            query
        )

        if explicit_grouping or ranking_grouping:
            group_by.append(dimension)

    return group_by


def extract_query_information(
    query: str
) -> QueryUnderstanding:

    normalized_query = preprocess_query(query)

    limit = extract_limit(normalized_query)
    year = extract_year(normalized_query)
    sort_order = extract_sort_order(normalized_query)

    intent = detect_intent(normalized_query)
    operation = detect_operation(normalized_query)

    entities = extract_entities(normalized_query)
    metrics = extract_metrics(normalized_query)

    keywords = extract_keywords(entities, metrics)

    aggregation = extract_aggregation(
        normalized_query,
        metrics
    )

    group_by = extract_group_by(normalized_query)

    filters = {}

    if year:
        filters["year"] = year

    return QueryUnderstanding(
        original_query=query,
        intent=intent,
        operation=operation,
        entities=entities,
        metrics=metrics,
        keywords=keywords,
        aggregation=aggregation,
        group_by=group_by,
        limit=limit,
        filters=filters,
        sort_order=sort_order,
        extraction_method="python"
    )
