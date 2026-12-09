import time

from dataclasses import replace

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

from app.security.sql_validator import (
    validate_and_repair_sql
)


def main():

    database_schema = get_database_schema()

    documents = create_metadata_documents(
        database_schema
    )

    retriever = HybridRetriever(documents)

    questions = [
        "Show customer names",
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

        plan = planning.plan

        generated = generate_sql(
            plan,
            database_schema
        )

        start = time.perf_counter()

        result = validate_and_repair_sql(
            generated,
            plan,
            linked_schema,
            database_schema
        )

        latency = time.perf_counter() - start

        print("Validation status:", result.status)

        print("Repair attempts:", result.repair_attempts)

        print(
            f"Validation latency: "
            f"{latency * 1000:.4f} ms"
        )

        assert result.status == "validated"

        print("\nVALIDATED SQL:")

        print(result.generated_sql.sql)

        # Test incorrect parameters

        print("\nSELF-CORRECTION TEST")

        incorrect = replace(
            generated,
            parameters={}
        )

        repaired = validate_and_repair_sql(
            incorrect,
            plan,
            linked_schema,
            database_schema
        )

        print("Status:", repaired.status)

        print("Reason:", repaired.reason)

        print("Repair attempts:", repaired.repair_attempts)

        print(
            "Restored parameters:",
            repaired.generated_sql.parameters
        )

        assert repaired.status == "repaired"

        assert (
            repaired.generated_sql.parameters
            == generated.parameters
        )

        # Test unsupported SQL

        print("\nUNSAFE SQL TEST")

        unsafe = replace(
            generated,
            sql="DELETE FROM public.customers"
        )

        rejected = validate_and_repair_sql(
            unsafe,
            plan,
            linked_schema,
            database_schema
        )

        print("Status:", rejected.status)

        print("Reason:", rejected.reason)

        assert rejected.status == "rejected"

        assert rejected.generated_sql is None

    print("\nALL SQL VALIDATION CHECKS PASSED")


if __name__ == "__main__":

    main()
