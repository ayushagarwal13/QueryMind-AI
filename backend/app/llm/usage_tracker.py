from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Iterator


# =========================================
# LLM USAGE DATA STRUCTURE
# =========================================

@dataclass
class LLMUsage:

    attempted_calls: int = 0

    successful_calls: int = 0

    failed_calls: int = 0

    responses_with_token_usage: int = 0

    responses_without_token_usage: int = 0

    prompt_tokens: int = 0

    completion_tokens: int = 0

    total_tokens: int = 0

    request_latency_ms: float = 0.0


# =========================================
# CONTEXT-LOCAL USAGE STORAGE
# =========================================

_active_usage: ContextVar[LLMUsage | None] = (
    ContextVar(
        "active_llm_usage",
        default=None
    )
)


# =========================================
# START AN ISOLATED TRACKING CONTEXT
# =========================================

@contextmanager
def capture_llm_usage() -> Iterator[LLMUsage]:

    usage = LLMUsage()

    token = _active_usage.set(usage)

    try:

        yield usage

    finally:

        _active_usage.reset(token)


# =========================================
# VALIDATE TOKEN COUNTS
# =========================================

def is_valid_token_count(value) -> bool:

    return (
        type(value) is int
        and value >= 0
    )


# =========================================
# RECORD AN LLM API CALL
# =========================================

def record_llm_call(
    elapsed_ms: float,
    succeeded: bool,
    response_usage=None
) -> None:

    usage = _active_usage.get()

    # Normal application calls outside a tracking
    # context must continue working unchanged.

    if usage is None:

        return

    usage.attempted_calls += 1

    usage.request_latency_ms += max(
        0.0,
        elapsed_ms
    )

    if not succeeded:

        usage.failed_calls += 1

        return

    usage.successful_calls += 1

    prompt_tokens = getattr(
        response_usage,
        "prompt_tokens",
        None
    )

    completion_tokens = getattr(
        response_usage,
        "completion_tokens",
        None
    )

    total_tokens = getattr(
        response_usage,
        "total_tokens",
        None
    )

    token_counts = [

        prompt_tokens,

        completion_tokens,

        total_tokens

    ]

    if not all(
        is_valid_token_count(value)
        for value in token_counts
    ):

        usage.responses_without_token_usage += 1

        return

    usage.responses_with_token_usage += 1

    usage.prompt_tokens += prompt_tokens

    usage.completion_tokens += completion_tokens

    usage.total_tokens += total_tokens
