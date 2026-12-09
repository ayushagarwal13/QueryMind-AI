import re


ENTITY_PATTERNS = {
    "customer": r"\b(customer|customers|buyer|buyers)\b",
    "city": r"\b(city|cities)\b",
    "region": r"\b(region|regions)\b",
    "product": r"\b(product|products|item|items)\b",
    "order": r"\b(order|orders)\b",
    "payment": r"\b(payment|payments)\b",
    "category": r"\b(category|categories)\b"
}


METRIC_PATTERNS = {
    "revenue": r"\b(revenue|earnings)\b",
    "sales": r"\b(sale|sales)\b",
    "price": r"\b(price|prices|cost)\b",
    "quantity": r"\b(quantity|quantities|units)\b",
    "amount": r"\b(amount|amounts)\b",
    "profit": r"\b(profit|profits)\b"
}


AGGREGATION_PATTERNS = {
    "count": r"\b(how many|count|number of)\b",
    "avg": r"\b(average|mean|avg)\b",
    "sum": r"\b(total|sum)\b",
    "min": r"\b(minimum|min)\b",
    "max": r"\b(maximum|max)\b"
}


def extract_entities(query: str) -> list[str]:

    entities = []

    for entity, pattern in ENTITY_PATTERNS.items():

        if re.search(pattern, query):
            entities.append(entity)

    return entities


def extract_metrics(query: str) -> list[str]:

    metrics = []

    for metric, pattern in METRIC_PATTERNS.items():

        if re.search(pattern, query):
            metrics.append(metric)

    return metrics


def extract_keywords(
    entities: list[str],
    metrics: list[str]
) -> list[str]:

    return list(dict.fromkeys(entities + metrics))


def extract_aggregation(
    query: str,
    metrics: list[str]
) -> str | None:

    matches = []

    for aggregation, pattern in AGGREGATION_PATTERNS.items():

        if re.search(pattern, query):
            matches.append(aggregation)

    if len(matches) == 1:
        return matches[0]

    if len(matches) > 1:
        return None

    if metrics in (["revenue"], ["sales"]):
        return "sum"

    return None
