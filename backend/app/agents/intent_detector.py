import re


INTENT_PATTERNS = {
    "comparison_analysis": (
        r"\b(compare|comparison|versus|vs|difference between)\b"
    ),

    "trend_analysis": (
        r"\b(trend|trends|growth|over time|month by month)\b"
    ),

    "count_analysis": (
        r"\b(how many|count|number of)\b"
    ),

    "average_analysis": (
        r"\b(average|mean|avg)\b"
    ),

    "revenue_analysis": (
        r"\b(revenue|sales|earnings)\b"
    ),

    "aggregation_analysis": (
        r"\b(total|sum|minimum|maximum)\b"
    ),

    "data_retrieval": (
        r"\b(show|list|display|fetch|get|find)\b"
    )
}


def detect_operation(query: str) -> str:

    write_pattern = (
        r"^(?:please\s+)?"
        r"(?:delete|drop|insert|update|truncate|alter|remove|modify)\b"
    )

    if re.search(write_pattern, query):
        return "write"

    read_pattern = (
        r"\b(show|list|display|fetch|get|find|"
        r"count|compare|calculate|what|which|how many)\b"
    )

    if re.search(read_pattern, query):
        return "read"

    return "unknown"


def detect_intent(query: str) -> str:

    if detect_operation(query) == "write":
        return "data_modification"

    for intent, pattern in INTENT_PATTERNS.items():

        if re.search(pattern, query):
            return intent

    return "unknown"
