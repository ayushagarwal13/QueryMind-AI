from app.db.schema_inspector import get_database_schema

from app.rag.metadata_documents import (
    create_metadata_documents
)

from app.rag.keyword_index import KeywordIndex
from app.rag.vector_index import VectorIndex

from app.rag.retrieval_service import (
    keyword_search,
    semantic_search
)

from app.rag.rank_fusion import reciprocal_rank_fusion


documents = create_metadata_documents(
    get_database_schema()
)


keyword_index = KeywordIndex()
keyword_index.build(documents)


vector_index = VectorIndex()
vector_index.build(documents)


query = "Show customer names"


keyword_results = keyword_search(
    query,
    keyword_index,
    top_k=5
)


semantic_results = semantic_search(
    query,
    vector_index,
    top_k=5
)


fused_results = reciprocal_rank_fusion(
    keyword_results,
    semantic_results
)


print("\nUSER QUERY:", query)

print("\nBM25 results:", len(keyword_results))

print("FAISS results:", len(semantic_results))

print("Unique combined results:", len(fused_results))

print("\nRRF SEARCH RESULTS")
print("=" * 70)


for result in fused_results:

    print(
        f"\nRank: {result.rank}"
        f"\nDocument: {result.document.document_id}"
        f"\nBM25 Rank: {result.keyword_rank}"
        f"\nFAISS Rank: {result.semantic_rank}"
        f"\nRRF Score: {result.score:.6f}"
    )
