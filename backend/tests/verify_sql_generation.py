import time

from app.db.schema_inspector import get_database_schema

from app.rag.metadata_documents import (
    create_metadata_documents
)

from app.rag.hybrid_retriever import HybridRetriever

from app.agents.query_understanding_engine import (
    understand_query
)

from app.agents.schema_linker import link_schema

from app.agents.llm_planner import (
    plan_query_with_fallback
)

from app.services.sql_builder import generate_sql


def main():

    database_schema = get_database_schema()

    documents = create_metadata_documents(
        database_schema
    )

    retriever = HybridRetriever(documents)

    questions = [
        "Show customer names",
        "Show customers from Lucknow",
        "Show products with price above 500",
        "Show total revenue by city in 2025",
        "Show top 5 cities by revenue in 2025",
        "Show top 5 cities"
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

        planning_result = plan_query_with_fallback(
            understanding,
            linked_schema,
            database_schema
        )

        print(
            "Planning status:",
            planning_result.status
        )

        if question == "Show top 5 cities":

            assert (
                planning_result.status
                == "clarification_required"
            )

            print(
                "Clarification:",
                planning_result.reason
            )

            continue

        assert planning_result.status == "planned"

        assert planning_result.plan is not None

        print(
            "Planning method:",
            planning_result.plan.planning_method
        )

        start = time.perf_counter()

        result = generate_sql(
            planning_result.plan,
            database_schema
        )

        latency = time.perf_counter() - start

        print("\nGENERATED SQL:")

        print(result.sql)

        print("\nPARAMETERS:")

        print(result.parameters)

        print(
            "Generation method:",
            result.generation_method
        )

        print(
            f"SQL generation latency: "
            f"{latency * 1000:.4f} ms"
        )

        assert result.sql.startswith("SELECT")

        assert "LIMIT" in result.sql

        if question == "Show top 5 cities by revenue in 2025":

            assert "SUM(" in result.sql

            assert result.sql.count("\nJOIN ") == 2

            assert "GROUP BY" in result.sql

            assert "ORDER BY" in result.sql

            assert list(result.parameters.values())[-1] == 5

    print("\nALL SQL GENERATION CHECKS PASSED")


if __name__ == "__main__":

    main()
