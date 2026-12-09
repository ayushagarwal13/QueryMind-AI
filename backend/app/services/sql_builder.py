from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.schemas.query_plan import QueryPlan

from app.agents.plan_validation import (
    NUMERIC_TYPES,
    get_column_type
)


MAX_RESULT_ROWS = 1000

OPERATORS = {
    "eq": "=",
    "neq": "!=",
    "gt": ">",
    "gte": ">=",
    "lt": "<",
    "lte": "<="
}


@dataclass
class GeneratedSQL:

    sql: str

    parameters: dict

    generation_method: str = "python"


def quote_identifier(identifier: str) -> str:

    if not identifier or "\x00" in identifier:

        raise ValueError("Invalid SQL identifier.")

    return '"' + identifier.replace('"', '""') + '"'


def quote_path(path: str) -> str:

    return ".".join(
        quote_identifier(part)
        for part in path.split(".")
    )


def convert_filter_value(value, data_type):

    if data_type in NUMERIC_TYPES:

        number = Decimal(str(value))

        if not number.is_finite():

            raise ValueError("Invalid numeric value.")

        return number

    if data_type == "DATE":

        return date.fromisoformat(str(value))

    return str(value)


def generate_sql(
    plan: QueryPlan,
    database_schema: dict
) -> GeneratedSQL:

    schema_name = database_schema["schema_name"]

    available_tables = {
        f"{schema_name}.{table['table_name']}": table
        for table in database_schema["tables"]
    }

    required_tables = set(plan.required_tables)

    if (
        plan.base_table not in required_tables
        or not required_tables.issubset(available_tables)
    ):

        raise ValueError("Invalid required tables.")

    def column_sql(column):

        table_name, column_name = column.rsplit(".", 1)

        if table_name not in required_tables:

            raise ValueError(
                f"Unexpected table: {table_name}"
            )

        get_column_type(column, available_tables)

        return quote_path(column)

    parameters = {}

    def bind_value(value):

        name = f"p{len(parameters)}"

        parameters[name] = value

        return f":{name}"

    # SELECT clause

    selections = []

    for item in plan.selections:

        expression = column_sql(item.column)

        if item.aggregation:

            expression = (
                f"{item.aggregation.upper()}({expression})"
            )

        selections.append(
            f"{expression} AS "
            f"{quote_identifier(item.alias)}"
        )

    clauses = [
        "SELECT\n    " + ",\n    ".join(selections),
        f"FROM {quote_path(plan.base_table)}"
    ]

    # JOIN clauses

    joined_tables = {plan.base_table}

    remaining_joins = list(plan.joins)

    while remaining_joins:

        for index, relationship in enumerate(remaining_joins):

            source = relationship.source_table
            target = relationship.target_table

            if source in joined_tables and target in joined_tables:

                raise ValueError("Redundant join relationship.")

            if source in joined_tables:

                next_table = target

            elif target in joined_tables:

                next_table = source

            else:

                continue

            if (
                not relationship.source_columns
                or len(relationship.source_columns)
                != len(relationship.target_columns)
            ):

                raise ValueError("Invalid join columns.")

            conditions = []

            for source_column, target_column in zip(
                relationship.source_columns,
                relationship.target_columns
            ):

                conditions.append(
                    f"{column_sql(f'{source}.{source_column}')} "
                    f"= "
                    f"{column_sql(f'{target}.{target_column}')}"
                )

            clauses.append(
                f"JOIN {quote_path(next_table)} "
                f"ON {' AND '.join(conditions)}"
            )

            joined_tables.add(next_table)

            remaining_joins.pop(index)

            break

        else:

            raise ValueError("Disconnected join relationship.")

    if joined_tables != required_tables:

        raise ValueError("Required tables are not connected.")

    # WHERE clause

    conditions = []

    for condition in plan.filters:

        column = column_sql(condition.column)

        data_type = get_column_type(
            condition.column,
            available_tables
        )

        placeholders = [
            bind_value(
                convert_filter_value(value, data_type)
            )
            for value in condition.values
        ]

        if condition.operator == "in":

            conditions.append(
                f"{column} IN ({', '.join(placeholders)})"
            )

        else:

            if len(placeholders) != 1:

                raise ValueError("Invalid filter values.")

            operator = OPERATORS[condition.operator]

            conditions.append(
                f"{column} {operator} {placeholders[0]}"
            )

    if conditions:

        clauses.append(
            "WHERE " + "\n    AND ".join(conditions)
        )

    # GROUP BY clause

    if plan.group_by:

        clauses.append(
            "GROUP BY " + ", ".join(
                column_sql(column)
                for column in plan.group_by
            )
        )

    # ORDER BY clause

    if plan.order_by:

        sorting = [
            f"{quote_identifier(item.alias)} "
            f"{item.direction.upper()}"
            for item in plan.order_by
        ]

        clauses.append(
            "ORDER BY " + ", ".join(sorting)
        )

    # LIMIT clause

    limit = (
        plan.limit
        if plan.limit is not None
        else MAX_RESULT_ROWS
    )

    clauses.append(
        f"LIMIT {bind_value(limit)}"
    )

    return GeneratedSQL(
        sql="\n".join(clauses),
        parameters=parameters
    )
