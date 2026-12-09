import re


def preprocess_query(query: str) -> str:
    """
    Normalize the user's question for rule-based extraction.
    """

    # Remove leading and trailing whitespace
    query = query.strip()

    # Reject empty queries
    if not query:
        raise ValueError("Query cannot be empty.")

    # Convert text to lowercase
    query = query.lower()

    # Replace multiple whitespace characters with one space
    query = re.sub(r"\s+", " ", query)

    return query
