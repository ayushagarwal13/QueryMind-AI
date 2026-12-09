import hashlib
import json

from copy import deepcopy
from dataclasses import dataclass
from threading import Lock

from app.db.schema_inspector import get_database_schema

from app.rag.metadata_documents import (
    create_metadata_documents
)

from app.rag.hybrid_retriever import HybridRetriever


def generate_schema_fingerprint(database_schema):

    serialized = json.dumps(
        database_schema,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


@dataclass(frozen=True)
class IndexSnapshot:

    database_schema: dict

    retriever: HybridRetriever

    fingerprint: str


class IndexManager:

    def __init__(self):

        self._retriever = None

        self._fingerprint = None

        self._database_schema = None

        self._document_count = 0

        self._lock = Lock()

    def _refresh_indexes(self):

        database_schema = get_database_schema()

        fingerprint = generate_schema_fingerprint(
            database_schema
        )

        if (
            self._retriever is not None
            and fingerprint == self._fingerprint
        ):

            return False

        documents = create_metadata_documents(
            database_schema
        )

        new_retriever = HybridRetriever(
            documents
        )

        # Replace resources only after successful construction.

        self._database_schema = deepcopy(
            database_schema
        )

        self._retriever = new_retriever

        self._fingerprint = fingerprint

        self._document_count = len(documents)

        return True

    def get_retriever(self):

        with self._lock:

            if self._retriever is None:

                self._refresh_indexes()

            return self._retriever

    def get_snapshot(self):

        with self._lock:

            if self._retriever is None:

                self._refresh_indexes()

            return IndexSnapshot(
                database_schema=deepcopy(
                    self._database_schema
                ),
                retriever=self._retriever,
                fingerprint=self._fingerprint
            )

    def refresh(self):

        with self._lock:

            return self._refresh_indexes()

    def get_index_status(self):

        with self._lock:

            return {
                "initialized": self._retriever is not None,
                "fingerprint": self._fingerprint,
                "keyword_documents": self._document_count,
                "indexed_vectors": self._document_count
            }


index_manager = IndexManager()
