from app.schemas.query_understanding import QueryUnderstanding

from app.agents.query_preprocessor import preprocess_query

from app.agents.query_extractor import (
    extract_sort_order,
    extract_limit
)


def validate_semantics(
    result: QueryUnderstanding
) -> QueryUnderstanding:

    query = preprocess_query(result.original_query)

    expected_sort = extract_sort_order(query)

    if expected_sort is not None:
        result.sort_order = expected_sort

    elif result.intent == "comparison_analysis":
        result.sort_order = None

    expected_limit = extract_limit(query)

    if expected_limit is not None:
        result.limit = expected_limit

    result.entities = [
        entity for entity in result.entities
        if entity.lower() not in {
            metric.lower() for metric in result.metrics
        }
    ]

    result.entities = list(dict.fromkeys(result.entities))

    result.metrics = list(dict.fromkeys(result.metrics))

    result.group_by = list(dict.fromkeys(result.group_by))

    # Ensure important business terms are present

    keywords = (
        result.keywords
        + result.entities
        + result.metrics
        + result.group_by
    )

    for value in result.filters.values():

        if isinstance(value, list):
            keywords.extend(value)

        else:
            keywords.append(value)

    result.keywords = list(dict.fromkeys(keywords))

    return result
