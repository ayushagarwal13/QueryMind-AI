class QueryUnderstandingError(Exception):
    """Base exception for query understanding errors."""
    pass


class InvalidQueryError(QueryUnderstandingError):
    """Raised when the user query is invalid."""
    pass


class WriteOperationError(QueryUnderstandingError):
    """Raised when a write operation is requested."""
    pass


class LLMResponseError(QueryUnderstandingError):
    """Raised when the LLM returns invalid output."""
    pass


class LLMServiceError(QueryUnderstandingError):
    """Raised when the LLM service fails."""
    pass


class LLMTimeoutError(LLMServiceError):
    """Raised when the LLM request times out."""
    pass
