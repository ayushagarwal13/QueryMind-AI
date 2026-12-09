import logging

from fastapi import APIRouter, HTTPException

from app.rag.index_manager import index_manager


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1",
    tags=["Database Intelligence"]
)


# =========================================
# METADATA STRUCTURE VALIDATION
# =========================================

def validate_schema_metadata(database_schema):

    if not isinstance(database_schema, dict):

        raise ValueError(
            "Invalid database schema structure."
        )

    schema_name = database_schema.get("schema_name")

    if schema_name is not None:

        if not isinstance(schema_name, str):

            raise ValueError(
                "Invalid schema name."
            )

    tables = database_schema.get("tables", [])

    if not isinstance(tables, list):

        raise ValueError(
            "Invalid tables collection."
        )

    for table in tables:

        if not isinstance(table, dict):

            raise ValueError(
                "Invalid table metadata."
            )

        columns = table.get("columns", [])

        if not isinstance(columns, list):

            raise ValueError(
                "Invalid columns collection."
            )

        foreign_keys = table.get("foreign_keys", [])

        if not isinstance(foreign_keys, list):

            raise ValueError(
                "Invalid foreign keys collection."
            )

    return tables


# =========================================
# SCHEMA SUMMARY ENDPOINT
# =========================================

@router.get(
    "/schema-summary",
    responses={
        503: {
            "description": "Database metadata unavailable."
        }
    }
)
def get_schema_summary():

    try:

        snapshot = index_manager.get_snapshot()

        database_schema = snapshot.database_schema

        tables = validate_schema_metadata(
            database_schema
        )

        table_count = len(tables)

        column_count = sum(

            len(table.get("columns", []))

            for table in tables

        )

        relationship_count = sum(

            len(table.get("foreign_keys", []))

            for table in tables

        )

        return {

            "database_type": "PostgreSQL",

            "schema_name": database_schema.get(
                "schema_name"
            ),

            "table_count": table_count,

            "column_count": column_count,

            "relationship_count": relationship_count

        }

    except Exception as error:

        logger.warning(
            "Schema summary unavailable: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=503,
            detail="Database metadata is currently unavailable."
        ) from None
