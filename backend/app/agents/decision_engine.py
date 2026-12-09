from app.schemas.query_understanding import QueryUnderstanding
from app.schemas.query_plan import PlanningResult
from app.schemas.query_decision import QueryDecision

from app.security.sql_validator import SQLValidationResult


def make_query_decision(
    understanding: QueryUnderstanding,
    planning: PlanningResult | None = None,
    validation: SQLValidationResult | None = None
) -> QueryDecision:

    evidence = []

    # 1. Reject write operations

    if understanding.operation == "write":

        return QueryDecision(
            action="rejected",
            reason="Write operations are not allowed."
        )

    # 2. Handle ambiguous questions

    if understanding.requires_clarification:

        return QueryDecision(
            action="clarification_required",
            reason=(
                understanding.clarification_question
                or "Please clarify your question."
            )
        )

    if understanding.operation != "read":

        return QueryDecision(
            action="rejected",
            reason="Only read operations are supported."
        )

    evidence.append("Read operation identified.")

    # 3. Check query planning status

    if planning is None:

        return QueryDecision(
            action="rejected",
            reason="Query plan is missing.",
            evidence=evidence
        )

    if planning.status == "clarification_required":

        return QueryDecision(
            action="clarification_required",
            reason=(
                planning.reason
                or "Please clarify your question."
            ),
            evidence=evidence
        )

    if planning.status == "fallback_required":

        return QueryDecision(
            action="review_required",
            reason="Query planning could not be completed.",
            evidence=evidence
        )

    if (
        planning.status != "planned"
        or planning.plan is None
    ):

        return QueryDecision(
            action="rejected",
            reason="No valid query plan available.",
            evidence=evidence
        )

    plan = planning.plan

    evidence.append("Structured query plan available.")

    evidence.append(
        f"Planning method: {plan.planning_method}"
    )

    # 4. Check SQL validation status

    if (
        validation is None
        or validation.status not in {"validated", "repaired"}
        or validation.generated_sql is None
    ):

        return QueryDecision(
            action="rejected",
            reason="SQL has not passed validation.",
            evidence=evidence
        )

    expected_attempts = (
        1 if validation.status == "repaired" else 0
    )

    if validation.repair_attempts != expected_attempts:

        return QueryDecision(
            action="rejected",
            reason="Invalid repair attempt state.",
            evidence=evidence
        )

    evidence.append("SQL validation passed.")

    if validation.status == "repaired":

        evidence.append(
            "SQL repaired and revalidated successfully."
        )

    # 5. Check requested result limit

    if understanding.limit is not None:

        if plan.limit != understanding.limit:

            return QueryDecision(
                action="review_required",
                reason="Query plan does not match requested limit.",
                evidence=evidence
            )

        evidence.append("Requested limit verified.")

    # 6. Check sorting requirements

    if understanding.sort_order is not None:

        if (
            not plan.order_by
            or plan.order_by[0].direction
            != understanding.sort_order
        ):

            return QueryDecision(
                action="review_required",
                reason="Query plan does not match requested sorting.",
                evidence=evidence
            )

        evidence.append("Requested sorting verified.")

    # 7. Check aggregation requirements

    if understanding.aggregation is not None:

        aggregations = {
            item.aggregation
            for item in plan.selections
        }

        if understanding.aggregation not in aggregations:

            return QueryDecision(
                action="review_required",
                reason="Query plan does not match requested aggregation.",
                evidence=evidence
            )

        evidence.append("Requested aggregation verified.")

    # 8. Final execution decision

    return QueryDecision(
        action="execute",
        reason="All required decision checks passed.",
        evidence=evidence
    )
