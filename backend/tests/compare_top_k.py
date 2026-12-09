from statistics import mean

from app.agents.query_understanding_engine import (
    understand_query
)

from app.rag.index_manager import index_manager

from app.rag.hybrid_retriever import (
    build_retrieval_query
)

from app.rag.retrieval_service import (
    keyword_search,
    semantic_search
)

from app.rag.rank_fusion import (
    reciprocal_rank_fusion
)

from tests.evaluate_retrieval import (
    test_cases,
    calculate_recall
)


CONFIGURATIONS = [
    (5, 5),
    (10, 5),
    (10, 10),
    (15, 10),
    (15, 15)
]


def main():

    retriever = index_manager.get_retriever()

    scores = {
        config: []
        for config in CONFIGURATIONS
    }

    complete_matches = {
        config: 0
        for config in CONFIGURATIONS
    }

    for question, expected in test_cases:

        print("\n" + "=" * 70)

        print("QUESTION:", question)

        understanding = understand_query(question)

        if (
            understanding.requires_clarification
            or understanding.operation != "read"
        ):

            print("Query not ready for retrieval.")

            for config in CONFIGURATIONS:
                scores[config].append(0.0)

            continue

        retrieval_query = build_retrieval_query(
            understanding
        )

        keyword_results = keyword_search(
            retrieval_query,
            retriever.keyword_index,
            top_k=15
        )

        semantic_results = semantic_search(
            retrieval_query,
            retriever.vector_index,
            top_k=15
        )

        for candidate_k, final_k in CONFIGURATIONS:

            fused_results = reciprocal_rank_fusion(
                keyword_results[:candidate_k],
                semantic_results[:candidate_k]
            )[:final_k]

            recall = calculate_recall(
                fused_results,
                expected
            )

            config = (candidate_k, final_k)

            scores[config].append(recall)

            if recall == 1.0:
                complete_matches[config] += 1

            print(
                f"Candidates={candidate_k} | "
                f"Final={final_k} | "
                f"Recall={recall:.2%}"
            )

    print("\n" + "=" * 70)

    print("FINAL TOP-K COMPARISON")

    for config in CONFIGURATIONS:

        candidate_k, final_k = config

        print(
            f"Candidates={candidate_k} | "
            f"Final={final_k} | "
            f"Average Recall={mean(scores[config]):.2%} | "
            f"Complete Matches="
            f"{complete_matches[config]}/{len(test_cases)}"
        )


if __name__ == "__main__":

    main()
