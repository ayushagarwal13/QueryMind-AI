from app.schemas.query_understanding import QueryUnderstanding


def handle_ambiguity(
    result: QueryUnderstanding
) -> QueryUnderstanding:

    if result.requires_clarification:

        if not result.clarification_question:
            result.clarification_question = (
                "Could you provide more details about "
                "the information you need?"
            )

        return result

    if result.operation == "unknown":

        result.requires_clarification = True

        result.clarification_question = (
            "What information would you like to retrieve?"
        )

    elif result.intent == "unknown":

        result.requires_clarification = True

        result.clarification_question = (
            "Could you explain what analysis you need?"
        )

    elif (
        result.limit is not None
        and result.sort_order is not None
        and not result.metrics
        and result.aggregation is None
    ):

        result.requires_clarification = True

        result.clarification_question = (
            "Which metric should be used to rank the results?"
        )

    elif not result.entities and not result.metrics:

        result.requires_clarification = True

        result.clarification_question = (
            "Which business entity or metric "
            "would you like to analyse?"
        )

    return result
