from rank_bm25 import BM25Okapi

from app.rag.text_processor import tokenize_text
from app.rag.metadata_documents import MetadataDocument


class KeywordIndex:

    def __init__(self):

        self.index = None

        self.documents: list[MetadataDocument] = []

        self.tokenized_documents: list[list[str]] = []

    def build(
        self,
        documents: list[MetadataDocument]
    ) -> None:

        if not documents:
            raise ValueError("Metadata documents cannot be empty.")

        tokenized_documents = [
            tokenize_text(document.content)
            for document in documents
        ]

        index = BM25Okapi(tokenized_documents)

        self.index = index

        self.documents = list(documents)

        self.tokenized_documents = tokenized_documents

    def get_total_documents(self) -> int:

        return len(self.documents)
