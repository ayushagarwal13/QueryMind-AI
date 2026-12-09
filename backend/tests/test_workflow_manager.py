import pytest

from copy import deepcopy
from unittest.mock import Mock

from app.rag.index_manager import IndexManager
from app.agents.workflow_manager import WorkflowManager

from tests.test_query_planning import database_schema


@pytest.fixture
def resources(monkeypatch, database_schema):

    # Prepare complete database metadata.

    schema = deepcopy(database_schema)

    for table in schema["tables"]:

        table.setdefault("description", "")
        table.setdefault("primary_keys", [])
        table.setdefault("foreign_keys", [])

        for column in table["columns"]:

            column.setdefault("description", "")
            column.setdefault("nullable", True)

    source = {
        "schema": schema
    }

    schema_loader = Mock(
        side_effect=lambda: deepcopy(source["schema"])
    )

    retriever_builder = Mock(
        side_effect=lambda documents: object()
    )

    graph_builder = Mock(
        side_effect=lambda schema, retriever: object()
    )

    monkeypatch.setattr(
        "app.rag.index_manager.get_database_schema",
        schema_loader
    )

    monkeypatch.setattr(
        "app.rag.index_manager.HybridRetriever",
        retriever_builder
    )

    monkeypatch.setattr(
        "app.agents.workflow_manager.build_workflow",
        graph_builder
    )

    indexes = IndexManager()

    manager = WorkflowManager(indexes)

    return {
        "source": source,
        "indexes": indexes,
        "manager": manager,
        "schema_loader": schema_loader,
        "retriever_builder": retriever_builder,
        "graph_builder": graph_builder
    }


def change_schema(resources):

    resources["source"]["schema"]["tables"][0][
        "description"
    ] = "Updated schema metadata."


def test_graph_reuse(resources):

    manager = resources["manager"]

    graph1 = manager.get_graph()

    graph2 = manager.get_graph()

    assert graph1 is graph2

    resources[
        "graph_builder"
    ].assert_called_once()

    resources[
        "retriever_builder"
    ].assert_called_once()

    resources[
        "schema_loader"
    ].assert_called_once()


def test_unchanged_schema_refresh(resources):

    manager = resources["manager"]

    original = manager.get_graph()

    changed = manager.refresh()

    assert changed is False

    assert manager.get_graph() is original

    resources[
        "graph_builder"
    ].assert_called_once()


def test_changed_schema_refresh(resources):

    manager = resources["manager"]

    original = manager.get_graph()

    old_fingerprint = manager.get_status()[
        "fingerprint"
    ]

    change_schema(resources)

    changed = manager.refresh()

    assert changed is True

    assert manager.get_graph() is not original

    assert manager.get_status()[
        "fingerprint"
    ] != old_fingerprint

    assert resources[
        "graph_builder"
    ].call_count == 2

    assert resources[
        "retriever_builder"
    ].call_count == 2


def test_snapshot_isolation(resources):

    indexes = resources["indexes"]

    snapshot1 = indexes.get_snapshot()

    snapshot1.database_schema["tables"].clear()

    snapshot2 = indexes.get_snapshot()

    assert snapshot2.database_schema["tables"]

    assert (
        snapshot1.retriever
        is snapshot2.retriever
    )

    assert (
        snapshot1.fingerprint
        == snapshot2.fingerprint
    )


def test_failed_index_refresh(resources):

    manager = resources["manager"]

    original = manager.get_graph()

    old_status = manager.get_status()

    change_schema(resources)

    resources[
        "retriever_builder"
    ].side_effect = RuntimeError(
        "Index construction failed."
    )

    with pytest.raises(RuntimeError):

        manager.refresh()

    assert manager.get_graph() is original

    assert manager.get_status() == old_status


def test_graph_compilation_recovery(resources):

    manager = resources["manager"]

    original = manager.get_graph()

    change_schema(resources)

    builder = resources["graph_builder"]

    builder.side_effect = RuntimeError(
        "Graph compilation failed."
    )

    with pytest.raises(RuntimeError):

        manager.refresh()

    builder.side_effect = (
        lambda schema, retriever: object()
    )

    recovered = manager.get_graph()

    assert recovered is not original

    status = manager.get_status()

    assert (
        status["fingerprint"]
        == status["indexes"]["fingerprint"]
    )


def test_external_index_refresh(resources):

    manager = resources["manager"]

    original = manager.get_graph()

    change_schema(resources)

    assert resources["indexes"].refresh() is True

    updated = manager.get_graph()

    assert updated is not original

    status = manager.get_status()

    assert (
        status["fingerprint"]
        == status["indexes"]["fingerprint"]
    )
