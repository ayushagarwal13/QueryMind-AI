from sqlalchemy import text

from app.db.readonly_connection import get_reader_engine
from app.db.schema_inspector import get_database_schema

from app.rag.metadata_documents import create_metadata_documents
from app.rag.hybrid_retriever import HybridRetriever

from app.agents.query_understanding_engine import understand_query
from app.agents.schema_linker import link_schema
from app.agents.llm_planner import plan_query_with_fallback
from app.agents.decision_engine import make_query_decision

from app.services.sql_builder import generate_sql
from app.security.sql_validator import validate_and_repair_sql
from app.services.sql_executor import execute_query


def verify_permissions():

    reader_engine = get_reader_engine()

    tables = [
        "public.customers",
        "public.products",
        "public.orders",
        "public.order_items",
        "public.payments"
    ]

    with reader_engine.connect() as connection:

        username = connection.execute(
            text("SELECT current_user")
        ).scalar_one()

        read_only = connection.execute(
            text("SHOW transaction_read_only")
        ).scalar_one()

        print("Database username:", username)

        print("Read-only mode:", read_only)

        assert username == "querymind_reader"

        assert read_only == "on"

        for table in tables:

            can_select, can_write = connection.execute(
                text(
                    """
                    SELECT
                        has_table_privilege(
                            current_user,
                            :table_name,
                            'SELECT'
                        ),
                        has_table_privilege(
                            current_user,
                            :table_name,
                            'INSERT, UPDATE, DELETE, TRUNCATE'
                        )
                    """
                ),
                {"table_name": table}
            ).one()

            print(
                table,
                "SELECT:", can_select,
                "WRITE:", can_write
            )

            assert can_select is True

            assert can_write is False

    print("\nDATABASE PERMISSION CHECKS PASSED")


def main():

    verify_permissions()

    database_schema = get_database_schema()

    documents = create_metadata_documents(
        database_schema
    )

    retriever = HybridRetriever(documents)

    questions = [
        "Show customer names",
        "Count customers",
        "Show customers from Lucknow",
        "Show products with price above 500",
        "Show top 5 cities by revenue in 2025"
    ]

    for question in questions:

        print("\n" + "=" * 70)

        print("QUESTION:", question)

        understanding = understand_query(question)

        retrieval = retriever.retrieve(
            understanding
        )

        linked_schema = link_schema(
            retrieval,
            database_schema
        )

        planning = plan_query_with_fallback(
            understanding,
            linked_schema,
            database_schema
        )

        assert planning.status == "planned"

        generated = generate_sql(
            planning.plan,
            database_schema
        )

        validation = validate_and_repair_sql(
            generated,
            planning.plan,
            linked_schema,
            database_schema
        )

        decision = make_query_decision(
            understanding,
            planning,
            validation
        )

        assert decision.action == "execute"

        result = execute_query(
            understanding,
            planning,
            validation,
            decision,
            linked_schema,
            database_schema
        )

        print("Execution status:", result.status)

        print("Reason:", result.reason)

        print("Columns:", result.columns)

        print("Total rows returned:", result.row_count)

        print(
            "Database validation:",
            result.database_validation_passed
        )

        print(
            "EXPLAIN latency:",
            result.explain_time_ms,
            "ms"
        )

        print(
            "Execution latency:",
            result.execution_time_ms,
            "ms"
        )

        assert result.status == "executed"

        assert result.database_validation_passed

        assert result.row_count <= 1000

        if question == "Show top 5 cities by revenue in 2025":

            assert result.row_count <= 5

        print("\nFIRST 5 RESULT ROWS:")

        for row in result.rows[:5]:

            print(row)

    print("\nALL SQL EXECUTION CHECKS PASSED")


if __name__ == "__main__":

    main()
