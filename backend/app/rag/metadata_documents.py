from typing import Literal

from pydantic import BaseModel


class MetadataDocument(BaseModel):

    document_id: str

    document_type: Literal["table", "column"]

    schema_name: str

    table_name: str

    column_name: str | None = None

    content: str


def create_metadata_documents(
    database_schema: dict
) -> list[MetadataDocument]:

    documents = []

    schema_name = database_schema["schema_name"]

    for table in database_schema["tables"]:

        table_name = table["table_name"]

        column_names = [
            column["column_name"]
            for column in table["columns"]
        ]

        # Create table-level document

        table_content = [
            f"Schema: {schema_name}",
            f"Table: {table_name}",
            f"Columns: {', '.join(column_names)}"
        ]

        if table["description"]:

            table_content.append(
                f"Description: {table['description']}"
            )

        if table["primary_keys"]:

            table_content.append(
                "Primary keys: "
                + ", ".join(table["primary_keys"])
            )

        for foreign_key in table["foreign_keys"]:

            source_columns = ", ".join(
                foreign_key["columns"]
            )

            target_columns = ", ".join(
                foreign_key["referenced_columns"]
            )

            table_content.append(
                f"Foreign key: {source_columns} "
                f"references "
                f"{foreign_key['referenced_schema']}."
                f"{foreign_key['referenced_table']}"
                f"({target_columns})"
            )

        documents.append(
            MetadataDocument(
                document_id=(
                    f"table:{schema_name}.{table_name}"
                ),
                document_type="table",
                schema_name=schema_name,
                table_name=table_name,
                content=". ".join(table_content)
            )
        )

        # Create column-level documents

        for column in table["columns"]:

            column_name = column["column_name"]

            column_content = [
                f"Schema: {schema_name}",
                f"Table: {table_name}",
                f"Column: {column_name}",
                f"Data type: {column['data_type']}",
                f"Nullable: {column['nullable']}"
            ]

            if column["description"]:

                column_content.append(
                    f"Description: {column['description']}"
                )

            if column_name in table["primary_keys"]:

                column_content.append(
                    "Primary key column"
                )

            for foreign_key in table["foreign_keys"]:

                if column_name in foreign_key["columns"]:

                    column_content.append(
                        "Part of foreign key referencing "
                        f"{foreign_key['referenced_schema']}."
                        f"{foreign_key['referenced_table']}"
                    )

            documents.append(
                MetadataDocument(
                    document_id=(
                        f"column:{schema_name}."
                        f"{table_name}.{column_name}"
                    ),
                    document_type="column",
                    schema_name=schema_name,
                    table_name=table_name,
                    column_name=column_name,
                    content=". ".join(column_content)
                )
            )

    return documents
