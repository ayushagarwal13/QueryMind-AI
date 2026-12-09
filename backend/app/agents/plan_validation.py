from datetime import date
from decimal import Decimal, InvalidOperation

from app.schemas.query_plan import PlanDraft


NUMERIC_TYPES = {
    "INTEGER",
    "BIGINT",
    "SMALLINT",
    "NUMERIC",
    "DECIMAL",
    "REAL",
    "FLOAT",
    "DOUBLE PRECISION"
}


def get_column_type(column, available_tables):

    table_name, column_name = column.rsplit(".", 1)

    for item in available_tables[table_name]["columns"]:

        if item["column_name"] == column_name:

            return (
                item["data_type"]
                .split("(")[0]
                .strip()
                .upper()
            )

    raise ValueError(f"Unknown column: {column}")


def validate_data_types(
    draft: PlanDraft,
    available_tables: dict
):

    for item in draft.selections:

        data_type = get_column_type(
            item.column,
            available_tables
        )

        if item.aggregation in {"sum", "avg"}:

            if data_type not in NUMERIC_TYPES:

                raise ValueError(
                    f"Non-numeric aggregation: {item.column}"
                )

    for condition in draft.filters:

        data_type = get_column_type(
            condition.column,
            available_tables
        )

        for value in condition.values:

            if data_type in NUMERIC_TYPES:

                try:

                    number = Decimal(str(value))

                    if not number.is_finite():

                        raise ValueError(
                            "Non-finite numeric value."
                        )

                except (InvalidOperation, ValueError):

                    raise ValueError(
                        f"Invalid numeric filter: "
                        f"{condition.column}"
                    )

            elif data_type == "DATE":

                try:

                    date.fromisoformat(str(value))

                except ValueError:

                    raise ValueError(
                        f"Invalid date filter: "
                        f"{condition.column}"
                    )


def validate_aggregation_joins(
    draft: PlanDraft,
    required_tables: list[str],
    joins: list[dict]
):

    for item in draft.selections:

        if item.aggregation not in {
            "sum", "avg", "count"
        }:

            continue

        aggregation_table = item.column.rsplit(
            ".", 1
        )[0]

        reachable_tables = {aggregation_table}

        changed = True

        while changed:

            changed = False

            for relationship in joins:

                source = relationship["source_table"]
                target = relationship["target_table"]

                if (
                    source in reachable_tables
                    and target not in reachable_tables
                ):

                    reachable_tables.add(target)

                    changed = True

        if not set(required_tables).issubset(
            reachable_tables
        ):

            raise ValueError(
                "Unsafe aggregation: joins may "
                "duplicate aggregated records."
            )
