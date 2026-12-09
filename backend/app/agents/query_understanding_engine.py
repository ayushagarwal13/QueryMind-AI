from app.agents.query_extractor import (
    extract_query_information
)

from app.agents.fallback_decider import (
    decide_fallback
)

from app.agents.deterministic_extractor import (
    extract_deterministic_query
)

from app.agents.llm_extractor import extract_with_llm

from app.agents.semantic_validator import (
    validate_semantics
)

from app.agents.ambiguity_handler import (
    handle_ambiguity
)

from app.schemas.query_understanding import (
    QueryUnderstanding
)

from app.agents.exceptions import (
    InvalidQueryError,
    WriteOperationError
)


# =========================================
# HYBRID QUERY UNDERSTANDING ENGINE
# =========================================

def understand_query(query: str) -> QueryUnderstanding:

    # Validate the user input.

    if not isinstance(query, str) or not query.strip():

        raise InvalidQueryError(
            "Query cannot be empty and must be a string."
        )

    # Existing Python extraction.

    python_result = extract_query_information(query)

    decision = decide_fallback(python_result)

    # Preserve existing write-operation rejection.

    if decision.route == "reject":

        raise WriteOperationError(
            decision.reason
        )

    # Attempt complete deterministic extraction.

    deterministic_result = extract_deterministic_query(
        query
    )

    if deterministic_result is not None:

        result = deterministic_result

    elif decision.route == "python":

        result = python_result

    else:

        result = extract_with_llm(query)

    # Preserve secondary operation validation.

    if result.operation == "write":

        raise WriteOperationError(
            "Write operations are not allowed."
        )

    # Preserve semantic validation.

    result = validate_semantics(result)

    # Preserve ambiguity handling.

    result = handle_ambiguity(result)

    return result
