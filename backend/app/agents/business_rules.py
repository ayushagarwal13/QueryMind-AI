import re

from decimal import Decimal

from app.schemas.query_plan import (
    PlanDraft,
    SelectItem
)


def normalize_product_listing(
    question: str,
    draft: PlanDraft
) -> PlanDraft:

    normalized = " ".join(
        question.lower().split()
    )

    match = re.fullmatch(
        r"show products with price above "
        r"([0-9]+(?:\.[0-9]+)?)",
        normalized
    )

    if not match:

        return draft

    requested_price = Decimal(
        match.group(1)
    )

    if draft.base_table != "public.products":

        raise ValueError(
            "Incorrect product listing table."
        )

    if len(draft.filters) != 1:

        raise ValueError(
            "Incorrect product price filters."
        )

    condition = draft.filters[0]

    if (
        condition.column != "public.products.unit_price"
        or condition.operator != "gt"
        or len(condition.values) != 1
    ):

        raise ValueError(
            "Incorrect product price condition."
        )

    try:

        actual_price = Decimal(
            str(condition.values[0])
        )

    except ArithmeticError as error:

        raise ValueError(
            "Invalid product price."
        ) from error

    if actual_price != requested_price:

        raise ValueError(
            "Product price does not match the request."
        )

    if draft.group_by or any(
        item.aggregation
        for item in draft.selections
    ):

        raise ValueError(
            "Unexpected product aggregation."
        )

    return draft.model_copy(
        update={
            "selections": [
                SelectItem(
                    column="public.products.product_name",
                    alias="product_name"
                ),
                SelectItem(
                    column="public.products.unit_price",
                    alias="unit_price"
                )
            ]
        }
    )
