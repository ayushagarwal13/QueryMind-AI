from app.schemas.query_understanding import QueryUnderstanding

from app.schemas.query_plan import (
    PlanDraft,
    QueryPlan,
    PlanningResult
)

from app.agents.schema_linker import SchemaLinkResult

from app.agents.rule_based_planner import (
    create_rule_based_plan
)

from app.agents.plan_validation import (
    validate_data_types,
    validate_aggregation_joins
)

from app.db.join_graph import (
    create_join_graph,
    discover_required_joins
)


def finalize_plan(
    draft: PlanDraft,
    linked_schema: SchemaLinkResult,
    database_schema: dict,
    planning_method: str = "python"
) -> QueryPlan:

    schema_name = database_schema["schema_name"]

    available_tables = {
        f"{schema_name}.{table['table_name']}": table
        for table in database_schema["tables"]
    }

    if draft.base_table not in available_tables:

        raise ValueError(
            f"Unknown base table: {draft.base_table}"
        )

    required_tables = [draft.base_table]

    referenced_columns = [

        item.column
        for item in draft.selections

    ] + [

        condition.column
        for condition in draft.filters

    ] + draft.group_by

    # Validate referenced columns

    for column in referenced_columns:

        parts = column.split(".")

        if len(parts) != 3:

            raise ValueError(
                f"Invalid column reference: {column}"
            )

        table_name = ".".join(parts[:2])

        column_name = parts[2]

        if table_name not in available_tables:

            raise ValueError(
                f"Unknown table: {table_name}"
            )

        columns = {
            item["column_name"]
            for item in available_tables[
                table_name
            ]["columns"]
        }

        if column_name not in columns:

            raise ValueError(
                f"Unknown column: {column}"
            )

        if table_name not in required_tables:

            required_tables.append(table_name)

    # Validate retrieved candidates

    candidate_tables = set(
        linked_schema.candidate_tables
    )

    if not set(required_tables).issubset(
        candidate_tables
    ):

        raise ValueError(
            "Required tables are missing from "
            "the retrieved metadata."
        )

    # Validate filter value counts

    for condition in draft.filters:

        if (
            condition.operator != "in"
            and len(condition.values) != 1
        ):

            raise ValueError(
                "Invalid number of filter values."
            )

    # Validate aliases and sorting

    aliases = [
        item.alias
        for item in draft.selections
    ]

    if len(aliases) != len(set(aliases)):

        raise ValueError(
            "Duplicate selection aliases."
        )

    for sort in draft.order_by:

        if sort.alias not in aliases:

            raise ValueError(
                f"Unknown sorting alias: {sort.alias}"
            )

    # Validate grouping

    has_aggregation = any(
        item.aggregation is not None
        for item in draft.selections
    )

    if has_aggregation:

        for item in draft.selections:

            if (
                item.aggregation is None
                and item.column not in draft.group_by
            ):

                raise ValueError(
                    f"Missing GROUP BY column: "
                    f"{item.column}"
                )

    elif draft.group_by:

        raise ValueError(
            "Grouping without aggregation "
            "is not supported yet."
        )

    # Validate data types

    validate_data_types(
        draft,
        available_tables
    )

    # Discover required joins

    graph = create_join_graph(
        database_schema
    )

    joins = discover_required_joins(
        graph,
        required_tables
    )

    # Include intermediate tables

    for relationship in joins:

        for table in [
            relationship["source_table"],
            relationship["target_table"]
        ]:

            if table not in required_tables:

                required_tables.append(table)

    # Prevent unsafe aggregation joins

    validate_aggregation_joins(
        draft,
        required_tables,
        joins
    )

    return QueryPlan(

        **draft.model_dump(),

        required_tables=required_tables,

        joins=joins,

        planning_method=planning_method
    )


def plan_query(
    understanding: QueryUnderstanding,
    linked_schema: SchemaLinkResult,
    database_schema: dict
) -> PlanningResult:

    if understanding.operation == "write":

        return PlanningResult(
            status="rejected",
            reason="Write operations are not allowed."
        )

    if understanding.requires_clarification:

        return PlanningResult(
            status="clarification_required",
            reason=understanding.clarification_question
        )

    if understanding.operation != "read":

        return PlanningResult(
            status="rejected",
            reason="Only read operations are supported."
        )

    draft = create_rule_based_plan(
        understanding,
        linked_schema
    )

    if draft is None:

        return PlanningResult(
            status="fallback_required",
            reason="No supported Python planning rule."
        )

    try:

        plan = finalize_plan(
            draft,
            linked_schema,
            database_schema,
            planning_method="python"
        )

    except ValueError as error:

        return PlanningResult(
            status="fallback_required",
            reason=str(error)
        )

    return PlanningResult(
        status="planned",
        plan=plan
    )
