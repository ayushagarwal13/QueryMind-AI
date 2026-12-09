import time

from app.db.schema_inspector import get_database_schema

from app.rag.metadata_documents import (
    create_metadata_documents
)

from app.rag.hybrid_retriever import HybridRetriever

from app.agents.workflow_graph import (
    build_workflow,
    NODE_SEQUENCE
)


def main():

    database_schema = get_database_schema()

    documents = create_metadata_documents(
        database_schema
    )

    retriever = HybridRetriever(documents)

    graph = build_workflow(
        database_schema,
        retriever
    )

    test_cases = [
        (
            "Count customers",
            "executed"
        ),
        (
            "Show products with price above 500",
            "executed"
        ),
        (
            "Show top 5 cities by revenue in 2025",
            "executed"
        ),
        (
            "Show top 5 cities",
            "clarification_required"
        ),
        (
            "Delete all customers",
            "rejected"
        )
    ]

    for question, expected_status in test_cases:

        print("\n" + "=" * 70)

        print("QUESTION:", question)

        start = time.perf_counter()

        result = graph.invoke({
            "question": question
        })

        latency = (
            time.perf_counter() - start
        ) * 1000

        print("Status:", result["status"])

        print("Reason:", result.get("reason"))

        print(
            "Visited nodes:",
            " -> ".join(result["trace"])
        )

        print(
            f"Pipeline latency: {latency:.2f} ms"
        )

        assert result["status"] == expected_status

        if expected_status == "executed":

            assert result["trace"] == NODE_SEQUENCE

            execution = result["execution"]

            print("Columns:", execution.columns)

            print("Rows returned:", execution.row_count)

            if question == "Count customers":

                assert execution.rows[0][
                    "total_customers"
                ] == 5000

            if question == "Show products with price above 500":

                assert execution.columns == [
                    "product_name",
                    "unit_price"
                ]

                assert execution.row_count == 496

            if question == "Show top 5 cities by revenue in 2025":

                assert execution.row_count == 5

            print("\nFIRST 5 ROWS:")

            for row in execution.rows[:5]:

                print(row)

        else:

            assert "execution" not in result

            assert "execution" not in result["trace"]

            if question == "Delete all customers":

                assert result["trace"] == [
                    "understanding"
                ]

    print("\nALL LANGGRAPH INTEGRATION CHECKS PASSED")


if __name__ == "__main__":

    main()
