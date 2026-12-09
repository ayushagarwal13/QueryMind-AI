import pytest
import numpy as np

from app.schemas.query_understanding import QueryUnderstanding

from app.rag.metadata_documents import (
    MetadataDocument,
    create_metadata_documents
)

from app.rag.text_processor import tokenize_text
from app.rag.keyword_index import KeywordIndex
from app.rag.vector_index import VectorIndex

from app.rag.retrieval_service import (
    RetrievalResult,
    keyword_search,
    semantic_search
)

from app.rag.rank_fusion import reciprocal_rank_fusion

from app.rag.hybrid_retriever import (
    HybridRetriever,
    build_retrieval_query
)

from app.rag.index_manager import (
    IndexManager,
    generate_schema_fingerprint
)


@pytest.fixture
def documents():

    return [
        MetadataDocument(
            document_id="doc1",
            document_type="column",
            schema_name="public",
            table_name="customers",
            column_name="customer_name",
            content="customer name"
        ),
        MetadataDocument(
            document_id="doc2",
            document_type="column",
            schema_name="public",
            table_name="customers",
            column_name="city",
            content="city location"
        ),
        MetadataDocument(
            document_id="doc3",
            document_type="column",
            schema_name="public",
            table_name="payments",
            column_name="amount",
            content="payment amount"
        )
    ]


@pytest.fixture
def sample_schema():

    return {
        "schema_name": "public",
        "tables": [
            {
                "table_name": "customers",
                "description": "",
                "columns": [
                    {
                        "column_name": "city",
                        "data_type": "VARCHAR(100)",
                        "nullable": False,
                        "description": ""
                    }
                ],
                "primary_keys": [],
                "foreign_keys": []
            }
        ]
    }


@pytest.fixture(autouse=True)
def mock_embedding_model(monkeypatch):

    def mock_embeddings(texts):

        vectors = []

        for text in texts:

            text = text.lower()

            if "city" in text or "location" in text:

                vectors.append([1.0, 0.0, 0.0])

            elif "payment" in text or "amount" in text:

                vectors.append([0.0, 1.0, 0.0])

            else:

                vectors.append([0.0, 0.0, 1.0])

        return np.array(
            vectors,
            dtype=np.float32
        )

    monkeypatch.setattr(
        "app.rag.vector_index.generate_embeddings",
        mock_embeddings
    )

    monkeypatch.setattr(
        "app.rag.retrieval_service.generate_embeddings",
        mock_embeddings
    )


def test_tokenization():

    result = tokenize_text(
        "Customer_Name!"
    )

    assert result == ["customer", "name"]


def test_metadata_document_creation(sample_schema):

    documents = create_metadata_documents(
        sample_schema
    )

    assert len(documents) == 2

    assert documents[0].document_type == "table"

    assert documents[1].document_type == "column"

    assert documents[1].column_name == "city"


def test_keyword_search(documents):

    index = KeywordIndex()
    index.build(documents)

    results = keyword_search(
        "customer name",
        index,
        top_k=3
    )

    assert results[0].document.document_id == "doc1"


def test_keyword_no_match(documents):

    index = KeywordIndex()
    index.build(documents)

    results = keyword_search(
        "airplane",
        index
    )

    assert results == []


def test_semantic_search(documents):

    index = VectorIndex()
    index.build(documents)

    results = semantic_search(
        "city location",
        index,
        top_k=1
    )

    assert len(results) == 1

    assert results[0].document.document_id == "doc2"

    assert results[0].score == pytest.approx(1.0)


def test_semantic_top_k_limit(documents):

    index = VectorIndex()
    index.build(documents)

    results = semantic_search(
        "city",
        index,
        top_k=100
    )

    assert len(results) == 3


def test_reciprocal_rank_fusion(documents):

    keyword_results = [
        RetrievalResult(
            document=documents[0],
            score=5.0,
            rank=1
        ),
        RetrievalResult(
            document=documents[1],
            score=3.0,
            rank=2
        )
    ]

    semantic_results = [
        RetrievalResult(
            document=documents[0],
            score=0.9,
            rank=1
        ),
        RetrievalResult(
            document=documents[2],
            score=0.8,
            rank=2
        )
    ]

    results = reciprocal_rank_fusion(
        keyword_results,
        semantic_results
    )

    assert len(results) == 3

    assert results[0].document.document_id == "doc1"

    assert results[0].score == pytest.approx(
        2 / 61
    )


def test_query_expansion():

    understanding = QueryUnderstanding(
        original_query="Show customers from Lucknow",
        entities=["customer", "city"],
        filters={"city": ["Lucknow"]},
        operation="read"
    )

    result = build_retrieval_query(
        understanding
    )

    assert result == (
        "Show customers from Lucknow customer city"
    )


def test_hybrid_retrieval(documents):

    retriever = HybridRetriever(documents)

    understanding = QueryUnderstanding(
        original_query="Show customer name",
        entities=["customer"],
        operation="read"
    )

    result = retriever.retrieve(
        understanding,
        candidate_k=3,
        final_k=2
    )

    assert result.status == "retrieved"

    assert len(result.results) == 2

    assert (
        result.results[0].document.document_id
        == "doc1"
    )


def test_clarification_skips_retrieval(
    documents,
    monkeypatch
):

    retriever = HybridRetriever(documents)

    def unexpected_search(*args, **kwargs):

        pytest.fail(
            "Retrieval should have been skipped."
        )

    monkeypatch.setattr(
        "app.rag.hybrid_retriever.keyword_search",
        unexpected_search
    )

    monkeypatch.setattr(
        "app.rag.hybrid_retriever.semantic_search",
        unexpected_search
    )

    understanding = QueryUnderstanding(
        original_query="Show top 5 cities",
        operation="read",
        requires_clarification=True,
        clarification_question="Rank by which metric?"
    )

    result = retriever.retrieve(
        understanding
    )

    assert result.status == "clarification_required"

    assert result.results == []

    assert result.retrieval_query is None


def test_schema_fingerprint():

    schema_one = {"tables": ["customers"]}

    schema_two = {
        "tables": ["customers", "orders"]
    }

    assert (
        generate_schema_fingerprint(schema_one)
        == generate_schema_fingerprint(schema_one)
    )

    assert (
        generate_schema_fingerprint(schema_one)
        != generate_schema_fingerprint(schema_two)
    )


def test_index_reuse(
    sample_schema,
    monkeypatch
):

    monkeypatch.setattr(
        "app.rag.index_manager.get_database_schema",
        lambda: sample_schema
    )

    manager = IndexManager()

    first = manager.get_retriever()

    second = manager.get_retriever()

    assert first is second

    assert manager.refresh() is False

    assert manager.get_retriever() is first


def test_schema_change_rebuild(
    sample_schema,
    monkeypatch
):

    monkeypatch.setattr(
        "app.rag.index_manager.get_database_schema",
        lambda: sample_schema
    )

    manager = IndexManager()

    old_retriever = manager.get_retriever()

    sample_schema["tables"][0]["columns"].append({
        "column_name": "region",
        "data_type": "VARCHAR(100)",
        "nullable": False,
        "description": ""
    })

    assert manager.refresh() is True

    new_retriever = manager.get_retriever()

    assert old_retriever is not new_retriever

    status = manager.get_index_status()

    assert status["keyword_documents"] == 3

    assert status["indexed_vectors"] == 3


def test_refresh_failure(
    sample_schema,
    monkeypatch
):

    monkeypatch.setattr(
        "app.rag.index_manager.get_database_schema",
        lambda: sample_schema
    )

    manager = IndexManager()

    original_retriever = manager.get_retriever()

    original_status = manager.get_index_status()

    def failed_schema_extraction():

        raise RuntimeError(
            "Database connection failed."
        )

    monkeypatch.setattr(
        "app.rag.index_manager.get_database_schema",
        failed_schema_extraction
    )

    with pytest.raises(RuntimeError):

        manager.refresh()

    assert (
        manager.get_retriever()
        is original_retriever
    )

    assert (
        manager.get_index_status()
        == original_status
    )
