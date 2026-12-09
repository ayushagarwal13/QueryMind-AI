from pydantic import BaseModel, Field

from app.rag.hybrid_retriever import (
    HybridRetrievalResult
)


class SchemaLinkResult(BaseModel):

    candidate_tables: list[str] = Field(
        default_factory=list
    )

    candidate_columns: list[str] = Field(
        default_factory=list
    )

    table_metadata: dict[str, dict] = Field(
        default_factory=dict
    )


def link_schema(
    retrieval_result: HybridRetrievalResult,
    database_schema: dict
) -> SchemaLinkResult:

    if retrieval_result.status != "retrieved":

        return SchemaLinkResult()

    schema_name = database_schema["schema_name"]

    available_tables = {
        f"{schema_name}.{table['table_name']}": table
        for table in database_schema["tables"]
    }

    candidate_tables = []
    candidate_columns = []

    for result in retrieval_result.results:

        document = result.document

        table_name = (
            f"{document.schema_name}."
            f"{document.table_name}"
        )

        if table_name not in available_tables:

            raise ValueError(
                f"Retrieved unknown table: {table_name}"
            )

        if table_name not in candidate_tables:

            candidate_tables.append(table_name)

        if document.document_type == "column":

            available_columns = {
                column["column_name"]
                for column in available_tables[
                    table_name
                ]["columns"]
            }

            if document.column_name not in available_columns:

                raise ValueError(
                    f"Retrieved unknown column: "
                    f"{document.column_name}"
                )

            column_name = (
                f"{table_name}."
                f"{document.column_name}"
            )

            if column_name not in candidate_columns:

                candidate_columns.append(column_name)

    selected_metadata = {
        table_name: available_tables[table_name]
        for table_name in candidate_tables
    }

    return SchemaLinkResult(
        candidate_tables=candidate_tables,
        candidate_columns=candidate_columns,
        table_metadata=selected_metadata
    )
