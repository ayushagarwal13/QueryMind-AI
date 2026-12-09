from app.db.schema_inspector import get_database_schema

from app.rag.metadata_documents import (
    create_metadata_documents
)

from app.agents.query_understanding_engine import (
    understand_query
)

from app.rag.hybrid_retriever import HybridRetriever


database_schema = get_database_schema()

documents = create_metadata_documents(
    database_schema
)

retriever = HybridRetriever(documents)


questions = [
    "Show customer names",
    "Show customers from Lucknow",
    "Show top 5 cities"
]


for question in questions:

    print("\n" + "=" * 70)

    print("USER QUESTION:", question)

    understanding = understand_query(question)

    print(
        "Extraction method:",
        understanding.extraction_method
    )

    result = retriever.retrieve(
        understanding,
        candidate_k=5,
        final_k=5
    )

    print("Status:", result.status)

    print(
        "Retrieval query:",
        result.retrieval_query
    )

    print(
        "Total retrieved documents:",
        len(result.results)
    )

    if result.status == "clarification_required":

        print(
            "Clarification:",
            understanding.clarification_question
        )

        continue

    for item in result.results:

        print(
            f"Rank: {item.rank} | "
            f"Document: {item.document.document_id} | "
            f"Score: {item.score:.6f}"
        )
