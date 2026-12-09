from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.llm import nvidia_client

from app.llm.usage_tracker import (
    capture_llm_usage,
    record_llm_call
)


# =========================================
# TEST HELPER
# =========================================

def make_token_usage(
    prompt=100,
    completion=50,
    total=150
):

    return SimpleNamespace(
        prompt_tokens=prompt,
        completion_tokens=completion,
        total_tokens=total
    )


def make_response(
    content="READY",
    finish_reason="stop",
    usage=None
):

    return SimpleNamespace(

        usage=usage,

        choices=[
            SimpleNamespace(
                finish_reason=finish_reason,
                message=SimpleNamespace(
                    content=content
                )
            )
        ]

    )


# =========================================
# TEST 1 — NO ACTIVE TRACKING CONTEXT
# =========================================

def test_record_without_context():

    record_llm_call(
        elapsed_ms=100.0,
        succeeded=True,
        response_usage=make_token_usage()
    )

    with capture_llm_usage() as usage:

        assert usage.attempted_calls == 0

        assert usage.total_tokens == 0


# =========================================
# TEST 2 — MULTIPLE API CALL AGGREGATION
# =========================================

def test_multiple_call_aggregation():

    with capture_llm_usage() as usage:

        record_llm_call(
            elapsed_ms=100.0,
            succeeded=True,
            response_usage=make_token_usage(
                100, 50, 150
            )
        )

        record_llm_call(
            elapsed_ms=200.0,
            succeeded=True,
            response_usage=make_token_usage(
                200, 100, 300
            )
        )

    assert usage.attempted_calls == 2

    assert usage.successful_calls == 2

    assert usage.failed_calls == 0

    assert usage.responses_with_token_usage == 2

    assert usage.prompt_tokens == 300

    assert usage.completion_tokens == 150

    assert usage.total_tokens == 450

    assert usage.request_latency_ms == 300.0


# =========================================
# TESTS 3-6 — INVALID TOKEN INFORMATION
# =========================================

@pytest.mark.parametrize(
    "response_usage",
    [
        None,

        SimpleNamespace(
            prompt_tokens=100
        ),

        make_token_usage(
            -100, 50, 150
        ),

        make_token_usage(
            True, 50, 150
        )
    ]
)
def test_invalid_token_information(
    response_usage
):

    with capture_llm_usage() as usage:

        record_llm_call(
            elapsed_ms=100.0,
            succeeded=True,
            response_usage=response_usage
        )

    assert usage.attempted_calls == 1

    assert usage.successful_calls == 1

    assert usage.responses_with_token_usage == 0

    assert usage.responses_without_token_usage == 1

    assert usage.prompt_tokens == 0

    assert usage.completion_tokens == 0

    assert usage.total_tokens == 0


# =========================================
# TEST 7 — FAILED API CALL
# =========================================

def test_failed_call_tracking():

    with capture_llm_usage() as usage:

        record_llm_call(
            elapsed_ms=500.0,
            succeeded=False
        )

    assert usage.attempted_calls == 1

    assert usage.successful_calls == 0

    assert usage.failed_calls == 1

    assert usage.request_latency_ms == 500.0

    assert usage.responses_with_token_usage == 0

    assert usage.responses_without_token_usage == 0


# =========================================
# TEST 8 — NESTED CONTEXT RESTORATION
# =========================================

def test_nested_context_restoration():

    with capture_llm_usage() as outer_usage:

        record_llm_call(
            elapsed_ms=100.0,
            succeeded=True,
            response_usage=make_token_usage(
                100, 50, 150
            )
        )

        with pytest.raises(RuntimeError):

            with capture_llm_usage() as inner_usage:

                record_llm_call(
                    elapsed_ms=200.0,
                    succeeded=True,
                    response_usage=make_token_usage(
                        200, 100, 300
                    )
                )

                raise RuntimeError(
                    "Simulated failure"
                )

        record_llm_call(
            elapsed_ms=50.0,
            succeeded=True,
            response_usage=make_token_usage(
                50, 25, 75
            )
        )

    assert outer_usage.attempted_calls == 2

    assert outer_usage.total_tokens == 225

    assert inner_usage.attempted_calls == 1

    assert inner_usage.total_tokens == 300


# =========================================
# TEST 9 — CONCURRENT USAGE ISOLATION
# =========================================

def test_concurrent_usage_isolation():

    barrier = Barrier(2)

    def run_request(prompt_tokens):

        with capture_llm_usage() as usage:

            barrier.wait(timeout=5)

            record_llm_call(
                elapsed_ms=100.0,
                succeeded=True,
                response_usage=make_token_usage(
                    prompt_tokens,
                    50,
                    prompt_tokens + 50
                )
            )

            barrier.wait(timeout=5)

        return usage

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        first_future = executor.submit(
            run_request,
            100
        )

        second_future = executor.submit(
            run_request,
            500
        )

        first = first_future.result()

        second = second_future.result()

    assert first is not second

    assert first.attempted_calls == 1

    assert second.attempted_calls == 1

    assert first.prompt_tokens == 100

    assert second.prompt_tokens == 500

    assert first.total_tokens == 150

    assert second.total_tokens == 550


# =========================================
# TEST 10 — NVIDIA CLIENT SUCCESS
# =========================================

def test_nvidia_client_success(monkeypatch):

    mock_create = Mock(

        return_value=make_response(
            content=" READY ",
            usage=make_token_usage()
        )

    )

    monkeypatch.setattr(
        nvidia_client.client.chat.completions,
        "create",
        mock_create
    )

    with capture_llm_usage() as usage:

        result = nvidia_client.generate_response(
            prompt="Reply READY."
        )

    assert result == "READY"

    assert usage.attempted_calls == 1

    assert usage.successful_calls == 1

    assert usage.failed_calls == 0

    assert usage.total_tokens == 150

    assert usage.request_latency_ms >= 0

    mock_create.assert_called_once()


# =========================================
# TEST 11 — NVIDIA CLIENT EXCEPTION
# =========================================

def test_nvidia_client_failure(monkeypatch):

    mock_create = Mock(

        side_effect=RuntimeError(
            "Simulated provider failure"
        )

    )

    monkeypatch.setattr(
        nvidia_client.client.chat.completions,
        "create",
        mock_create
    )

    with capture_llm_usage() as usage:

        with pytest.raises(RuntimeError):

            nvidia_client.generate_response(
                prompt="Test request."
            )

    assert usage.attempted_calls == 1

    assert usage.successful_calls == 0

    assert usage.failed_calls == 1

    assert usage.request_latency_ms >= 0

    mock_create.assert_called_once()


# =========================================
# TESTS 12-13 — UNUSABLE LLM RESPONSES
# =========================================

@pytest.mark.parametrize(
    "content,finish_reason",
    [
        ("Incomplete answer", "length"),
        ("   ", "stop")
    ]
)
def test_unusable_llm_response(
    monkeypatch,
    content,
    finish_reason
):

    mock_create = Mock(

        return_value=make_response(
            content=content,
            finish_reason=finish_reason,
            usage=make_token_usage()
        )

    )

    monkeypatch.setattr(
        nvidia_client.client.chat.completions,
        "create",
        mock_create
    )

    with capture_llm_usage() as usage:

        with pytest.raises(ValueError):

            nvidia_client.generate_response(
                prompt="Test request."
            )

    # The provider returned a response and
    # reported tokens, even though the content
    # could not be used.

    assert usage.attempted_calls == 1

    assert usage.successful_calls == 1

    assert usage.total_tokens == 150


# =========================================
# TEST 14 — MISSING PROVIDER USAGE
# =========================================

def test_nvidia_client_missing_usage(
    monkeypatch
):

    mock_create = Mock(

        return_value=make_response(
            content="READY",
            usage=None
        )

    )

    monkeypatch.setattr(
        nvidia_client.client.chat.completions,
        "create",
        mock_create
    )

    with capture_llm_usage() as usage:

        result = nvidia_client.generate_response(
            prompt="Reply READY."
        )

    assert result == "READY"

    assert usage.attempted_calls == 1

    assert usage.successful_calls == 1

    assert usage.responses_with_token_usage == 0

    assert usage.responses_without_token_usage == 1

    assert usage.total_tokens == 0
