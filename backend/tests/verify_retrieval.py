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


database_schema = get_database_schema()

documents = create_metadata_documents(
    database_schema
)


keyword_index = KeywordIndex()
keyword_index.build(documents)


vector_index = VectorIndex()
vector_index.build(documents)


query = "Show customer names"


print("\nUSER QUERY:", query)


print("\nBM25 SEARCH RESULTS")
print("=" * 60)

keyword_results = keyword_search(
    query,
    keyword_index,
    top_k=5
)

for result in keyword_results:

    print(
        f"Rank: {result.rank} | "
        f"Document: {result.document.document_id} | "
        f"Score: {result.score:.4f}"
    )


print("\nFAISS SEARCH RESULTS")
print("=" * 60)

semantic_results = semantic_search(
    query,
    vector_index,
    top_k=5
)

for result in semantic_results:

    print(
        f"Rank: {result.rank} | "
        f"Document: {result.document.document_id} | "
        f"Score: {result.score:.4f}"
    )
