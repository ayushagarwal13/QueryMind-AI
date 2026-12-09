from time import perf_counter

from openai import OpenAI

from app.config import settings

from app.llm.usage_tracker import record_llm_call


# =========================================
# NVIDIA CLIENT CONFIGURATION
# =========================================

client = OpenAI(

    base_url=settings.NVIDIA_BASE_URL,

    api_key=settings.NVIDIA_API_KEY.get_secret_value(),

    timeout=30.0,

    max_retries=0

)


# =========================================
# AVAILABLE MODELS
# =========================================

def list_available_models() -> list[str]:

    response = client.models.list()

    return sorted(
        model.id for model in response
    )


# =========================================
# LLM RESPONSE GENERATION
# =========================================

def generate_response(
    prompt: str,
    temperature: float = 0.0,
    max_tokens: int = 512,
    enable_thinking: bool = False
) -> str:

    start_time = perf_counter()

    try:

        response = client.chat.completions.create(

            model=settings.NVIDIA_MODEL,

            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            temperature=temperature,

            max_tokens=max_tokens,

            extra_body={
                "chat_template_kwargs": {
                    "enable_thinking": enable_thinking
                }
            }

        )

    except Exception:

        elapsed_ms = (
            perf_counter() - start_time
        ) * 1000

        record_llm_call(

            elapsed_ms=elapsed_ms,

            succeeded=False

        )

        # Preserve the original exception behaviour.

        raise

    elapsed_ms = (
        perf_counter() - start_time
    ) * 1000

    # Record usage before checking response content.
    # Truncated or empty responses may still consume
    # tokens on the provider side.

    record_llm_call(

        elapsed_ms=elapsed_ms,

        succeeded=True,

        response_usage=getattr(
            response,
            "usage",
            None
        )

    )

    choice = response.choices[0]

    if choice.finish_reason == "length":

        raise ValueError(
            "LLM response was truncated."
        )

    content = choice.message.content

    if not content or not content.strip():

        raise ValueError(
            "LLM returned an empty response."
        )

    return content.strip()
