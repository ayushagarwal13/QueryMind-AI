import time

from statistics import mean

from app.agents.query_understanding_engine import (
    understand_query
)

from app.agents.exceptions import QueryUnderstandingError

from app.rag.index_manager import index_manager

from app.rag.hybrid_retriever import build_retrieval_query

from app.rag.retrieval_service import (
    keyword_search,
    semantic_search
)

from app.rag.rank_fusion import reciprocal_rank_fusion


TOP_K = 5


test_cases = [
    (
        "Show customer names",
        {"column:public.customers.customer_name"}
    ),
    (
        "Show customers from Lucknow",
        {"column:public.customers.city"}
    ),
    (
        "Show all products",
        {"table:public.products"}
    ),
    (
        "Show product prices",
        {"column:public.products.unit_price"}
    ),
    (
        "Show order dates",
        {"column:public.orders.order_date"}
    ),
    (
        "Show payment methods",
        {"column:public.payments.payment_method"}
    ),
    (
        "Show product categories",
        {"column:public.products.category"}
    ),
    (
        "Show total revenue by city in 2025",
        {
            "column:public.customers.city",
            "column:public.payments.amount",
            "column:public.payments.payment_status",
            "column:public.orders.order_date"
        }
    )
]


def calculate_recall(results, expected_documents):

    retrieved_documents = {
        result.document.document_id
        for result in results
    }

    matched_documents = (
        retrieved_documents & expected_documents
    )

    recall = (
        len(matched_documents)
        / len(expected_documents)
    )

    return recall


def main():

    print("\nINITIALIZING RETRIEVAL SYSTEM")

    start = time.perf_counter()

    retriever = index_manager.get_retriever()

    print(
        "Initialization latency:",
        round(time.perf_counter() - start, 4),
        "seconds"
    )

    recall_scores = {
        "BM25": [],
        "FAISS": [],
        "Hybrid": []
    }

    latency_scores = {
        "Node 1": [],
        "BM25": [],
        "FAISS": [],
        "Hybrid": []
    }

    failed_cases = 0

    for question, expected in test_cases:

        print("\n" + "=" * 70)

        print("QUESTION:", question)

        start = time.perf_counter()

        try:

            understanding = understand_query(question)

        except QueryUnderstandingError as error:

            print("Query understanding failed:", error)

            failed_cases += 1

            for scores in recall_scores.values():
                scores.append(0.0)

            continue

        node1_latency = time.perf_counter() - start

        if (
            understanding.requires_clarification
            or understanding.operation != "read"
        ):

            print("Query was not ready for retrieval.")

            failed_cases += 1

            for scores in recall_scores.values():
                scores.append(0.0)

            continue

        hybrid_start = time.perf_counter()

        retrieval_query = build_retrieval_query(
            understanding
        )

        print("Retrieval query:", retrieval_query)

        print("Expected documents:", sorted(expected))

        # BM25 retrieval

        start = time.perf_counter()

        keyword_results = keyword_search(
            retrieval_query,
            retriever.keyword_index,
            top_k=TOP_K
        )

        keyword_latency = time.perf_counter() - start

        # FAISS retrieval

        start = time.perf_counter()

        semantic_results = semantic_search(
            retrieval_query,
            retriever.vector_index,
            top_k=TOP_K
        )

        semantic_latency = time.perf_counter() - start

        # Hybrid retrieval

        hybrid_results = reciprocal_rank_fusion(
            keyword_results,
            semantic_results
        )[:TOP_K]

        hybrid_latency = time.perf_counter() - hybrid_start

        bm25_recall = calculate_recall(
            keyword_results,
            expected
        )

        faiss_recall = calculate_recall(
            semantic_results,
            expected
        )

        hybrid_recall = calculate_recall(
            hybrid_results,
            expected
        )

        recall_scores["BM25"].append(bm25_recall)

        recall_scores["FAISS"].append(faiss_recall)

        recall_scores["Hybrid"].append(hybrid_recall)

        latency_scores["Node 1"].append(node1_latency)

        latency_scores["BM25"].append(keyword_latency)

        latency_scores["FAISS"].append(semantic_latency)

        latency_scores["Hybrid"].append(hybrid_latency)

        print(f"\nBM25 Recall@5: {bm25_recall:.2%}")

        print(f"FAISS Recall@5: {faiss_recall:.2%}")

        print(f"Hybrid Recall@5: {hybrid_recall:.2%}")

        print(f"Hybrid latency: {hybrid_latency:.4f}s")

        print("\nHYBRID RESULTS:")

        for result in hybrid_results:

            print(
                result.rank,
                result.document.document_id
            )

        retrieved_ids = {
            result.document.document_id
            for result in hybrid_results
        }

        missing_documents = expected - retrieved_ids

        print(
            "Missing documents:",
            sorted(missing_documents)
        )

    print("\n" + "=" * 70)

    print("FINAL EVALUATION REPORT")

    print("Total questions:", len(test_cases))

    print("Query understanding failures:", failed_cases)

    print("\nAVERAGE RECALL@5")

    for method, scores in recall_scores.items():

        print(f"{method}: {mean(scores):.2%}")

    print("\nAVERAGE LATENCY")

    for method, scores in latency_scores.items():

        if scores:

            print(f"{method}: {mean(scores):.6f}s")

        else:

            print(f"{method}: No successful measurements")


if __name__ == "__main__":

    main()
