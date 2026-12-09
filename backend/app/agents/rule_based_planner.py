import re

from typing import Literal

from app.schemas.query_understanding import QueryUnderstanding

from app.schemas.query_plan import (
    PlanDraft,
    SelectItem,
    FilterCondition,
    SortItem
)

from app.agents.schema_linker import SchemaLinkResult

from app.agents.deterministic_extractor import (
    extract_product_price_filter
)


# =========================================
# SIMPLE QUERY CONFIGURATION
# =========================================

SIMPLE_QUERIES = {
    "show customer names":
        "public.customers.customer_name",

    "show product prices":
        "public.products.unit_price",

    "show order dates":
        "public.orders.order_date",

    "show payment methods":
        "public.payments.payment_method",

    "show product categories":
        "public.products.category"
}


COMMAND_PATTERN = (
    r"(?:please )?"
    r"(?:show|find|list|display|get)"
    r"(?: me)?"
    r"(?: the)?"
)


# =========================================
# DYNAMIC TABLE COLUMN SELECTION
# =========================================

def create_table_selection(
    table_name: str,
    linked_schema: SchemaLinkResult
) -> list[SelectItem]:

    metadata = linked_schema.table_metadata.get(
        table_name
    )

    if metadata is None:
        return []

    return [
        SelectItem(
            column=f"{table_name}.{column['column_name']}",
            alias=column["column_name"]
        )
        for column in metadata["columns"]
    ]


# =========================================
# REVENUE PLAN GENERATION
# =========================================

def create_revenue_plan(
    year: int,
    limit: int | None = None,
    direction: Literal["asc", "desc"] | None = None
) -> PlanDraft:

    if direction is None and limit is not None:
        direction = "desc"

    return PlanDraft(

        base_table="public.payments",

        selections=[
            SelectItem(
                column="public.customers.city",
                alias="city"
            ),

            SelectItem(
                column="public.payments.amount",
                aggregation="sum",
                alias="total_revenue"
            )
        ],

        filters=[
            FilterCondition(
                column="public.payments.payment_status",
                operator="eq",
                values=["successful"]
            ),

            FilterCondition(
                column="public.orders.order_date",
                operator="gte",
                values=[f"{year:04d}-01-01"]
            ),

            FilterCondition(
                column="public.orders.order_date",
                operator="lt",
                values=[f"{year + 1:04d}-01-01"]
            )
        ],

        group_by=[
            "public.customers.city"
        ],

        order_by=[
            SortItem(
                alias="total_revenue",
                direction=direction
            )
        ] if direction is not None else [],

        limit=limit
    )


# =========================================
# REVENUE QUERY PATTERN MATCHING
# =========================================

def match_revenue_query(
    question: str
) -> PlanDraft | None:

    revenue_match = re.fullmatch(

        rf"{COMMAND_PATTERN} "
        r"(?:total )?revenue by cit(?:y|ies) "
        r"in (?P<year>[0-9]{4})",

        question
    )

    if revenue_match:

        year = int(revenue_match.group("year"))

        if not 1 <= year <= 9998:
            return None

        return create_revenue_plan(year)

    ranking_match = re.fullmatch(

        rf"{COMMAND_PATTERN} "
        r"(?P<ranking>top|bottom) "
        r"(?P<limit>[0-9]+) "
        r"cities by (?:total )?revenue "
        r"in (?P<year>[0-9]{4})",

        question
    )

    if ranking_match:

        limit = int(ranking_match.group("limit"))

        year = int(ranking_match.group("year"))

        ranking = ranking_match.group("ranking")

        if not 1 <= limit <= 1000:
            return None

        if not 1 <= year <= 9998:
            return None

        direction = (
            "asc" if ranking == "bottom" else "desc"
        )

        return create_revenue_plan(
            year=year,
            limit=limit,
            direction=direction
        )

    rank_match = re.fullmatch(

        r"(?:please )?rank (?:the )?cities "
        r"by (?:total )?revenue "
        r"in (?P<year>[0-9]{4})",

        question
    )

    if rank_match:

        year = int(rank_match.group("year"))

        if not 1 <= year <= 9998:
            return None

        return create_revenue_plan(
            year=year,
            direction="desc"
        )

    return None


# =========================================
# PRODUCT PRICE FILTER PLANNING
# =========================================

def create_product_price_plan(
    understanding: QueryUnderstanding,
    normalized_question: str
) -> PlanDraft | None:

    # Only optimize supported deterministic
    # product retrieval queries.

    if understanding.extraction_method != "python":
        return None

    if understanding.operation != "read":
        return None

    if understanding.intent != "data_retrieval":
        return None

    if understanding.requires_clarification:
        return None

    # Reuse the same complete pattern from Node 1.

    expected = extract_product_price_filter(
        understanding.original_query,
        normalized_question
    )

    if expected is None:
        return None

    # Cross-check extracted information before
    # generating a deterministic plan.

    if understanding.filters != expected.filters:
        return None

    if understanding.entities != expected.entities:
        return None

    if understanding.metrics != expected.metrics:
        return None

    if understanding.aggregation is not None:
        return None

    if understanding.group_by:
        return None

    if understanding.sort_order is not None:
        return None

    if understanding.limit is not None:
        return None

    price_filter = expected.filters.get("price")

    if not isinstance(price_filter, list):
        return None

    if len(price_filter) != 2:
        return None

    operator, raw_price = price_filter

    if operator != ">":
        return None

    # The extractor restricts prices to valid
    # non-negative numbers with up to two
    # decimal places.

    price = (
        float(raw_price)
        if "." in raw_price
        else int(raw_price)
    )

    return PlanDraft(

        base_table="public.products",

        selections=[
            SelectItem(
                column="public.products.product_name",
                alias="product_name"
            ),

            SelectItem(
                column="public.products.unit_price",
                alias="unit_price"
            )
        ],

        filters=[
            FilterCondition(
                column="public.products.unit_price",
                operator="gt",
                values=[price]
            )
        ],

        group_by=[],

        order_by=[],

        limit=None
    )


# =========================================
# MAIN RULE-BASED PLANNER
# =========================================

def create_rule_based_plan(
    understanding: QueryUnderstanding,
    linked_schema: SchemaLinkResult
) -> PlanDraft | None:

    question = " ".join(
        understanding.original_query.split()
    ).rstrip("?.!").rstrip()

    normalized_question = question.lower()

    # -------------------------------------
    # Simple column retrieval
    # -------------------------------------

    if normalized_question in SIMPLE_QUERIES:

        column = SIMPLE_QUERIES[
            normalized_question
        ]

        table, column_name = column.rsplit(".", 1)

        return PlanDraft(
            base_table=table,
            selections=[
                SelectItem(
                    column=column,
                    alias=column_name
                )
            ]
        )

    # -------------------------------------
    # Retrieve all products or customers
    # -------------------------------------

    all_records = {
        "show all products": "public.products",
        "show all customers": "public.customers"
    }

    if normalized_question in all_records:

        table = all_records[normalized_question]

        selections = create_table_selection(
            table,
            linked_schema
        )

        if not selections:
            return None

        return PlanDraft(
            base_table=table,
            selections=selections
        )

    # -------------------------------------
    # Customer count
    # -------------------------------------

    if normalized_question in {
        "count customers",
        "how many customers are there"
    }:

        return PlanDraft(

            base_table="public.customers",

            selections=[
                SelectItem(
                    column="public.customers.customer_id",
                    aggregation="count",
                    alias="total_customers"
                )
            ]
        )

    # -------------------------------------
    # Customers from a single-word city
    # -------------------------------------

    city_match = re.fullmatch(

        r"show customers from ([A-Za-z]+)",

        question,

        flags=re.IGNORECASE
    )

    if city_match:

        city = understanding.filters.get("city")

        if isinstance(city, list):

            city = city[0] if len(city) == 1 else None

        if not isinstance(city, str):
            return None

        if city.casefold() != city_match.group(1).casefold():
            return None

        table = "public.customers"

        selections = create_table_selection(
            table,
            linked_schema
        )

        if not selections:
            return None

        return PlanDraft(

            base_table=table,

            selections=selections,

            filters=[
                FilterCondition(
                    column="public.customers.city",
                    operator="eq",
                    values=[city]
                )
            ]
        )

    # -------------------------------------
    # Revenue analysis
    # -------------------------------------

    revenue_plan = match_revenue_query(
        normalized_question
    )

    if revenue_plan is not None:
        return revenue_plan

    # -------------------------------------
    # Deterministic product price filtering
    # -------------------------------------

    product_plan = create_product_price_plan(
        understanding,
        normalized_question
    )

    if product_plan is not None:
        return product_plan

    # -------------------------------------
    # Unsupported rule: existing LLM fallback
    # -------------------------------------

    return None
