import logging

from threading import Lock

from app.rag.index_manager import index_manager

from app.agents.workflow_graph import build_workflow


logger = logging.getLogger(__name__)


class WorkflowManager:

    def __init__(self, indexes=None):

        self._index_manager = (
            indexes
            if indexes is not None
            else index_manager
        )

        self._graph = None

        self._fingerprint = None

        self._retriever = None

        self._lock = Lock()

    def _get_graph_locked(self):

        snapshot = (
            self._index_manager.get_snapshot()
        )

        if (
            self._graph is not None
            and self._fingerprint == snapshot.fingerprint
            and self._retriever is snapshot.retriever
        ):

            return self._graph

        new_graph = build_workflow(
            snapshot.database_schema,
            snapshot.retriever
        )

        self._graph = new_graph

        self._fingerprint = snapshot.fingerprint

        self._retriever = snapshot.retriever

        logger.info(
            "LangGraph workflow initialized successfully."
        )

        return self._graph

    def get_graph(self):

        with self._lock:

            return self._get_graph_locked()

    def refresh(self):

        with self._lock:

            changed = self._index_manager.refresh()

            self._get_graph_locked()

            return changed

    def get_status(self):

        with self._lock:

            return {
                "initialized": self._graph is not None,
                "fingerprint": self._fingerprint,
                "indexes": (
                    self._index_manager.get_index_status()
                )
            }


workflow_manager = WorkflowManager()
