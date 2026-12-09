from openai import APIError, APITimeoutError
from pydantic import ValidationError

from app.llm.nvidia_client import generate_response
from app.llm.prompts import build_query_understanding_prompt
from app.schemas.query_understanding import QueryUnderstanding

from app.agents.exceptions import (
    LLMResponseError,
    LLMServiceError,
    LLMTimeoutError
)


def extract_with_llm(query: str) -> QueryUnderstanding:

    prompt = build_query_understanding_prompt(query)

    try:

        response = generate_response(
            prompt=prompt,
            temperature=0.0,
            max_tokens=1024,
            enable_thinking=False
        )

    except APITimeoutError as error:

        raise LLMTimeoutError(
            "The AI service took too long to respond."
        ) from error

    except APIError as error:

        raise LLMServiceError(
            "The AI service could not complete the request."
        ) from error

    except ValueError as error:

        raise LLMResponseError(
            "The AI service returned an incomplete response."
        ) from error

    try:

        result = QueryUnderstanding.model_validate_json(
            response
        )

    except ValidationError as error:

        raise LLMResponseError(
            "The AI service returned invalid structured data."
        ) from error

    result.original_query = query
    result.extraction_method = "llm"

    return result
