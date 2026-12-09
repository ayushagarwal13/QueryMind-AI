import faiss

from app.rag.embedding_service import generate_embeddings
from app.rag.metadata_documents import MetadataDocument


class VectorIndex:

    def __init__(self):

        self.index = None

        self.documents: list[MetadataDocument] = []

    def build(
        self,
        documents: list[MetadataDocument]
    ) -> None:

        if not documents:
            raise ValueError("Metadata documents cannot be empty.")

        texts = [
            document.content
            for document in documents
        ]

        embeddings = generate_embeddings(texts)

        dimensions = embeddings.shape[1]

        index = faiss.IndexFlatIP(dimensions)

        index.add(embeddings)

        self.index = index

        self.documents = list(documents)

    def get_total_vectors(self) -> int:

        if self.index is None:
            return 0

        return self.index.ntotal
