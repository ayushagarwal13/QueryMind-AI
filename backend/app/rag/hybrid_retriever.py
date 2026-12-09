from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.query_understanding import QueryUnderstanding
from app.rag.metadata_documents import MetadataDocument
from app.rag.text_processor import tokenize_text
from app.rag.keyword_index import KeywordIndex
from app.rag.vector_index import VectorIndex

from app.rag.retrieval_service import (
    keyword_search,
    semantic_search
)

from app.rag.rank_fusion import (
    FusedResult,
    reciprocal_rank_fusion
)


class HybridRetrievalResult(BaseModel):

    query_understanding: QueryUnderstanding

    retrieval_query: str | None = None

    status: Literal[
        "retrieved",
        "clarification_required",
        "no_results"
    ]

    results: list[FusedResult] = Field(
        default_factory=list
    )


def build_retrieval_query(
    understanding: QueryUnderstanding
) -> str:

    original_query = understanding.original_query

    terms = (
        understanding.keywords
        + understanding.entities
        + understanding.metrics
        + understanding.group_by
        + list(understanding.filters.keys())
    )

    existing_tokens = set(
        tokenize_text(original_query)
    )

    extra_tokens = []

    for term in terms:

        for token in tokenize_text(term):

            if token not in existing_tokens:

                extra_tokens.append(token)

                existing_tokens.add(token)

    return " ".join(
        [original_query.strip()] + extra_tokens
    )


class HybridRetriever:

    def __init__(
        self,
        documents: list[MetadataDocument]
    ):

        self.keyword_index = KeywordIndex()
        self.keyword_index.build(documents)

        self.vector_index = VectorIndex()
        self.vector_index.build(documents)

    def retrieve(
        self,
        understanding: QueryUnderstanding,
        candidate_k: int = 10,
        final_k: int = 10
    ) -> HybridRetrievalResult:

        if candidate_k <= 0 or final_k <= 0:

            raise ValueError(
                "Top K values must be positive."
            )

        if understanding.operation == "write":

            raise ValueError(
                "Write operations are not allowed."
            )

        if understanding.requires_clarification:

            return HybridRetrievalResult(
                query_understanding=understanding,
                status="clarification_required"
            )

        if understanding.operation != "read":

            raise ValueError(
                "Only read operations are supported."
            )

        retrieval_query = build_retrieval_query(
            understanding
        )

        keyword_results = keyword_search(
            retrieval_query,
            self.keyword_index,
            top_k=candidate_k
        )

        semantic_results = semantic_search(
            retrieval_query,
            self.vector_index,
            top_k=candidate_k
        )

        fused_results = reciprocal_rank_fusion(
            keyword_results,
            semantic_results
        )

        final_results = fused_results[:final_k]

        return HybridRetrievalResult(
            query_understanding=understanding,
            retrieval_query=retrieval_query,
            status=(
                "retrieved"
                if final_results
                else "no_results"
            ),
            results=final_results
        )
