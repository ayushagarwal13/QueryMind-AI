import re

from app.schemas.query_understanding import (
    QueryUnderstanding
)


# =========================================
# SUPPORTED QUERY PATTERNS
# =========================================

REVENUE_RANKING_PATTERN = re.compile(

    r"(?:please )?"
    r"rank (?:the )?cities "
    r"by (?:total )?revenue "
    r"in (?P<year>(?:19|20)[0-9]{2})"

)


PRODUCT_PRICE_PATTERN = re.compile(

    r"(?:please )?"
    r"(?:show|find|list|display|get)"
    r"(?: me)?"
    r"(?: the)? "
    r"products with (?:a )?price "
    r"above (?P<price>[0-9]{1,10}(?:\.[0-9]{1,2})?)"

)


# =========================================
# DETERMINISTIC REVENUE EXTRACTION
# =========================================

def extract_revenue_ranking(
    query: str,
    normalized_query: str
) -> QueryUnderstanding | None:

    match = REVENUE_RANKING_PATTERN.fullmatch(
        normalized_query
    )

    if match is None:

        return None

    year = match.group("year")

    return QueryUnderstanding(

        original_query=query,

        intent="revenue_analysis",

        entities=["city"],

        keywords=["city", "revenue", year],

        metrics=["revenue"],

        filters={
            "year": year
        },

        aggregation="sum",

        group_by=["city"],

        sort_order="desc",

        limit=None,

        operation="read",

        requires_clarification=False,

        clarification_question=None,

        extraction_method="python"

    )


# =========================================
# DETERMINISTIC PRODUCT PRICE EXTRACTION
# =========================================

def extract_product_price_filter(
    query: str,
    normalized_query: str
) -> QueryUnderstanding | None:

    match = PRODUCT_PRICE_PATTERN.fullmatch(
        normalized_query
    )

    if match is None:

        return None

    price = match.group("price")

    return QueryUnderstanding(

        original_query=query,

        intent="data_retrieval",

        entities=["product"],

        keywords=[
            "product",
            "price",
            "above",
            ">",
            price
        ],

        metrics=[],

        filters={
            "price": [">", price]
        },

        aggregation=None,

        group_by=[],

        sort_order=None,

        limit=None,

        operation="read",

        requires_clarification=False,

        clarification_question=None,

        extraction_method="python"

    )


# =========================================
# MAIN DETERMINISTIC EXTRACTOR
# =========================================

def extract_deterministic_query(
    query: str
) -> QueryUnderstanding | None:

    normalized_query = " ".join(
        query.lower().split()
    ).rstrip("?.!").rstrip()

    result = extract_revenue_ranking(
        query,
        normalized_query
    )

    if result is not None:

        return result

    result = extract_product_price_filter(
        query,
        normalized_query
    )

    if result is not None:

        return result

    return None
