from app.db.schema_inspector import get_database_schema
from app.rag.metadata_documents import create_metadata_documents
from app.rag.hybrid_retriever import HybridRetriever

from app.agents.query_understanding_engine import understand_query
from app.agents.schema_linker import link_schema
from app.agents.llm_planner import plan_query_with_fallback

from app.services.sql_builder import generate_sql
from app.security.sql_validator import validate_and_repair_sql

from app.agents.decision_engine import make_query_decision


def main():

    database_schema = get_database_schema()

    documents = create_metadata_documents(
        database_schema
    )

    retriever = HybridRetriever(documents)

    test_cases = [
        ("Show customer names", "execute"),
        ("Show total revenue by city in 2025", "execute"),
        ("Show top 5 cities by revenue in 2025", "execute"),
        ("Show top 5 cities", "clarification_required")
    ]

    for question, expected_action in test_cases:

        print("\n" + "=" * 70)

        print("QUESTION:", question)

        understanding = understand_query(question)

        planning = None
        validation = None

        if not understanding.requires_clarification:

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

            if (
                planning.status == "planned"
                and planning.plan is not None
            ):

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

        print("\nFINAL DECISION:")

        print(decision.model_dump_json(indent=2))

        assert decision.action == expected_action, (
            f"Expected {expected_action}, "
            f"received {decision.action}"
        )

    print("\nALL QUERY DECISION CHECKS PASSED")


if __name__ == "__main__":

    main()
