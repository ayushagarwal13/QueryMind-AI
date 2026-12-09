from pydantic import BaseModel

from app.rag.metadata_documents import MetadataDocument
from app.rag.retrieval_service import RetrievalResult


class FusedResult(BaseModel):

    document: MetadataDocument

    score: float

    rank: int

    keyword_rank: int | None = None

    semantic_rank: int | None = None


def reciprocal_rank_fusion(
    keyword_results: list[RetrievalResult],
    semantic_results: list[RetrievalResult],
    k: int = 60
) -> list[FusedResult]:

    if k <= 0:
        raise ValueError("Ranking constant must be positive.")

    combined_results = {}

    # Process BM25 results

    for result in keyword_results:

        document_id = result.document.document_id

        combined_results[document_id] = {
            "document": result.document,
            "score": 1 / (k + result.rank),
            "keyword_rank": result.rank,
            "semantic_rank": None
        }

    # Process FAISS results

    for result in semantic_results:

        document_id = result.document.document_id

        if document_id in combined_results:

            combined_results[document_id]["score"] += (
                1 / (k + result.rank)
            )

            combined_results[document_id][
                "semantic_rank"
            ] = result.rank

        else:

            combined_results[document_id] = {
                "document": result.document,
                "score": 1 / (k + result.rank),
                "keyword_rank": None,
                "semantic_rank": result.rank
            }

    # Sort documents by combined RRF score

    ranked_results = sorted(
        combined_results.values(),
        key=lambda item: (
            -item["score"],
            item["document"].document_id
        )
    )

    fused_results = []

    for rank, result in enumerate(
        ranked_results,
        start=1
    ):

        fused_results.append(
            FusedResult(
                document=result["document"],
                score=result["score"],
                rank=rank,
                keyword_rank=result["keyword_rank"],
                semantic_rank=result["semantic_rank"]
            )
        )

    return fused_results
