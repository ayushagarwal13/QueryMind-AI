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


def main():

    database_schema = get_database_schema()

    documents = create_metadata_documents(
        database_schema
    )

    retriever = HybridRetriever(documents)

    test_cases = [
        (
            "Show customer names",
            "planned",
            "python"
        ),
        (
            "Show products with price above 500",
            "planned",
            "llm"
        ),
        (
            "Show orders where status is completed",
            "planned",
            "llm"
        ),
        (
            "Show top 5 cities by revenue in 2025",
            "planned",
            "python"
        ),
        (
            "Show top 5 cities",
            "clarification_required",
            None
        )
    ]

    for question, expected_status, expected_method in test_cases:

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

        start = time.perf_counter()

        result = plan_query_with_fallback(
            understanding,
            linked_schema,
            database_schema
        )

        latency = time.perf_counter() - start

        print(
            result.model_dump_json(indent=2)
        )

        print(
            f"Planning latency: {latency:.4f}s"
        )

        assert result.status == expected_status, (
            f"Expected {expected_status}, "
            f"received {result.status}"
        )

        if expected_method:

            assert result.plan is not None

            assert (
                result.plan.planning_method
                == expected_method
            )

        if question == "Show products with price above 500":

            assert result.plan.required_tables == [
                "public.products"
            ]

            assert len(result.plan.filters) == 1

            condition = result.plan.filters[0]

            assert (
                condition.column
                == "public.products.unit_price"
            )

            assert condition.operator == "gt"

            assert float(condition.values[0]) == 500

        if question == "Show orders where status is completed":

            assert result.plan.required_tables == [
                "public.orders"
            ]

            assert len(result.plan.filters) == 1

            condition = result.plan.filters[0]

            assert (
                condition.column
                == "public.orders.order_status"
            )

            assert condition.operator == "eq"

            assert condition.values == ["completed"]

    print("\nALL HYBRID PLANNING CHECKS PASSED")


if __name__ == "__main__":

    main()
