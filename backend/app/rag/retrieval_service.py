from pydantic import BaseModel

from app.rag.metadata_documents import MetadataDocument
from app.rag.text_processor import tokenize_text
from app.rag.embedding_service import generate_embeddings
from app.rag.keyword_index import KeywordIndex
from app.rag.vector_index import VectorIndex


class RetrievalResult(BaseModel):

    document: MetadataDocument

    score: float

    rank: int


def keyword_search(
    query: str,
    keyword_index: KeywordIndex,
    top_k: int = 5
) -> list[RetrievalResult]:

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("Top K must be positive.")

    if keyword_index.index is None:
        raise ValueError("BM25 index has not been built.")

    query_tokens = tokenize_text(query)

    if not query_tokens:
        return []

    scores = keyword_index.index.get_scores(
        query_tokens
    )

    query_words = set(query_tokens)

    matching_indices = [
        index
        for index, tokens in enumerate(
            keyword_index.tokenized_documents
        )
        if query_words.intersection(tokens)
    ]

    ranked_indices = sorted(
        matching_indices,
        key=lambda index: scores[index],
        reverse=True
    )[:top_k]

    results = []

    for rank, index in enumerate(
        ranked_indices,
        start=1
    ):

        results.append(
            RetrievalResult(
                document=keyword_index.documents[index],
                score=float(scores[index]),
                rank=rank
            )
        )

    return results


def semantic_search(
    query: str,
    vector_index: VectorIndex,
    top_k: int = 5
) -> list[RetrievalResult]:

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("Top K must be positive.")

    if vector_index.index is None:
        raise ValueError("FAISS index has not been built.")

    query_embedding = generate_embeddings([query])

    top_k = min(
        top_k,
        vector_index.get_total_vectors()
    )

    scores, indices = vector_index.index.search(
        query_embedding,
        top_k
    )

    results = []

    for rank, (score, index) in enumerate(
        zip(scores[0], indices[0]),
        start=1
    ):

        if index < 0:
            continue

        results.append(
            RetrievalResult(
                document=vector_index.documents[index],
                score=float(score),
                rank=rank
            )
        )

    return results
