from app.db.schema_inspector import get_database_schema

from app.rag.metadata_documents import (
    create_metadata_documents
)

from app.rag.hybrid_retriever import HybridRetriever

from app.agents.query_understanding_engine import (
    understand_query
)

from app.agents.schema_linker import link_schema

from app.agents.query_planner import plan_query

from app.schemas.query_understanding import QueryUnderstanding


def main():

    database_schema = get_database_schema()

    documents = create_metadata_documents(
        database_schema
    )

    retriever = HybridRetriever(documents)

    test_cases = [
        (
            "Show customer names",
            "planned"
        ),
        (
            "Show customers from Lucknow",
            "planned"
        ),
        (
            "Show all products",
            "planned"
        ),
        (
            "Show total revenue by city in 2025",
            "planned"
        ),
        (
            "Show top 5 cities by revenue in 2025",
            "planned"
        ),
        (
            "Show top 5 cities",
            "clarification_required"
        )
    ]

    for question, expected_status in test_cases:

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

        result = plan_query(
            understanding,
            linked_schema,
            database_schema
        )

        print(
            result.model_dump_json(indent=2)
        )

        assert result.status == expected_status, (
            f"Expected {expected_status}, "
            f"received {result.status}"
        )

        if result.plan:

            assert result.plan.planning_method == "python"

        if question == (
            "Show total revenue by city in 2025"
        ):

            assert set(result.plan.required_tables) == {
                "public.customers",
                "public.orders",
                "public.payments"
            }

            assert len(result.plan.joins) == 2

            assert len(result.plan.filters) == 3

            assert result.plan.group_by == [
                "public.customers.city"
            ]

        if question == (
            "Show top 5 cities by revenue in 2025"
        ):

            assert result.plan.limit == 5

            assert result.plan.order_by[0].direction == "desc"

    # Test unsupported query without a live LLM call

    unsupported = QueryUnderstanding(
        original_query=(
            "Compare product sales in 2024 and 2025"
        ),
        operation="read"
    )

    retrieval = retriever.retrieve(unsupported)

    linked_schema = link_schema(
        retrieval,
        database_schema
    )

    result = plan_query(
        unsupported,
        linked_schema,
        database_schema
    )

    print("\nUNSUPPORTED QUESTION TEST")

    print(result.model_dump_json(indent=2))

    assert result.status == "fallback_required"

    print("\nALL QUERY PLANNING CHECKS PASSED")


if __name__ == "__main__":

    main()
