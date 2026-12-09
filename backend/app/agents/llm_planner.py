from openai import APIError

from app.schemas.query_understanding import QueryUnderstanding

from app.schemas.query_plan import (
    PlanningResult,
    LLMPlanningResponse
)

from app.agents.schema_linker import SchemaLinkResult

from app.agents.query_planner import (
    plan_query,
    finalize_plan
)

from app.agents.planning_prompt import (
    build_planning_prompt
)

from app.agents.business_rules import (
    normalize_product_listing
)

from app.llm.nvidia_client import generate_response


def create_llm_plan(
    understanding: QueryUnderstanding,
    linked_schema: SchemaLinkResult,
    database_schema: dict
) -> PlanningResult:

    if understanding.operation != "read":

        return PlanningResult(
            status="rejected",
            reason="Only read operations are supported."
        )

    if understanding.requires_clarification:

        return PlanningResult(
            status="clarification_required",
            reason=understanding.clarification_question
        )

    if not linked_schema.candidate_tables:

        return PlanningResult(
            status="rejected",
            reason="No relevant database metadata found."
        )

    prompt = build_planning_prompt(
        understanding,
        linked_schema
    )

    try:

        response = generate_response(
            prompt,
            temperature=0,
            max_tokens=2048,
            enable_thinking=False
        )

        parsed_response = (
            LLMPlanningResponse.model_validate_json(
                response
            )
        )

    except APIError:

        return PlanningResult(
            status="fallback_required",
            reason="LLM planning service is unavailable."
        )

    except ValueError:

        return PlanningResult(
            status="rejected",
            reason="Invalid LLM planning response."
        )

    if parsed_response.status != "planned":

        if parsed_response.draft is not None:

            return PlanningResult(
                status="rejected",
                reason="Inconsistent LLM planning response."
            )

        if parsed_response.status == "clarification_required":

            return PlanningResult(
                status="clarification_required",
                reason=(
                    parsed_response.reason
                    or "Please clarify your question."
                )
            )

        return PlanningResult(
            status="rejected",
            reason=(
                parsed_response.reason
                or "Unsupported query operation."
            )
        )

    if parsed_response.draft is None:

        return PlanningResult(
            status="rejected",
            reason="LLM did not return a query plan."
        )

    try:

        # Apply deterministic business rules

        normalized_draft = normalize_product_listing(
            understanding.original_query,
            parsed_response.draft
        )

        # Validate the corrected plan

        plan = finalize_plan(
            normalized_draft,
            linked_schema,
            database_schema,
            planning_method="llm"
        )

    except ValueError as error:

        return PlanningResult(
            status="rejected",
            reason=f"Plan validation failed: {error}"
        )

    return PlanningResult(
        status="planned",
        plan=plan
    )


def plan_query_with_fallback(
    understanding: QueryUnderstanding,
    linked_schema: SchemaLinkResult,
    database_schema: dict
) -> PlanningResult:

    result = plan_query(
        understanding,
        linked_schema,
        database_schema
    )

    if (
        result.status == "fallback_required"
        and result.reason == "No supported Python planning rule."
    ):

        return create_llm_plan(
            understanding,
            linked_schema,
            database_schema
        )

    return result
