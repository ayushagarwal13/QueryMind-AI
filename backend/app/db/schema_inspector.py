from sqlalchemy import inspect

from app.db.connection import engine


def get_database_schema(
    schema_name: str = "public"
) -> dict:

    database_schema = {
        "schema_name": schema_name,
        "tables": []
    }

    with engine.connect() as connection:

        inspector = inspect(connection)

        table_names = inspector.get_table_names(
            schema=schema_name
        )

        for table_name in sorted(table_names):

            columns = inspector.get_columns(
                table_name,
                schema=schema_name
            )

            primary_key = inspector.get_pk_constraint(
                table_name,
                schema=schema_name
            )

            foreign_keys = inspector.get_foreign_keys(
                table_name,
                schema=schema_name
            )

            table_comment = inspector.get_table_comment(
                table_name,
                schema=schema_name
            )

            table_metadata = {
                "table_name": table_name,
                "description": table_comment.get("text") or "",
                "columns": [],
                "primary_keys": primary_key.get(
                    "constrained_columns", []
                ),
                "foreign_keys": []
            }

            for column in columns:

                table_metadata["columns"].append({
                    "column_name": column["name"],
                    "data_type": str(column["type"]),
                    "nullable": column["nullable"],
                    "description": column.get("comment") or ""
                })

            for foreign_key in foreign_keys:

                table_metadata["foreign_keys"].append({
                    "columns": foreign_key[
                        "constrained_columns"
                    ],
                    "referenced_schema": foreign_key.get(
                        "referred_schema"
                    ) or schema_name,
                    "referenced_table": foreign_key[
                        "referred_table"
                    ],
                    "referenced_columns": foreign_key[
                        "referred_columns"
                    ]
                })

            database_schema["tables"].append(
                table_metadata
            )

    return database_schema
