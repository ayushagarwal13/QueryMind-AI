from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import schema_summary


# =========================================
# ISOLATED API CLIENT
# =========================================

@pytest.fixture
def api_client():

    app = FastAPI()

    app.include_router(
        schema_summary.router
    )

    with TestClient(app) as client:

        yield client


def mock_schema(monkeypatch, database_schema):

    snapshot = SimpleNamespace(
        database_schema=database_schema
    )

    monkeypatch.setattr(
        schema_summary.index_manager,
        "get_snapshot",
        Mock(return_value=snapshot)
    )


def assert_metadata_unavailable(response):

    assert response.status_code == 503

    assert response.json() == {
        "detail": (
            "Database metadata is currently unavailable."
        )
    }


# =========================================
# TEST 1 — SNAPSHOT RETRIEVAL FAILURE
# =========================================

def test_snapshot_retrieval_failure(
    monkeypatch,
    api_client
):

    monkeypatch.setattr(
        schema_summary.index_manager,
        "get_snapshot",
        Mock(
            side_effect=RuntimeError(
                "Sensitive internal database information"
            )
        )
    )

    response = api_client.get(
        "/api/v1/schema-summary"
    )

    assert_metadata_unavailable(response)

    assert "Sensitive" not in response.text


# =========================================
# TEST 2 — INVALID SNAPSHOT
# =========================================

def test_invalid_snapshot(
    monkeypatch,
    api_client
):

    monkeypatch.setattr(
        schema_summary.index_manager,
        "get_snapshot",
        Mock(return_value=None)
    )

    response = api_client.get(
        "/api/v1/schema-summary"
    )

    assert_metadata_unavailable(response)


# =========================================
# TESTS 3-13 — MALFORMED METADATA
# =========================================

@pytest.mark.parametrize(
    "database_schema",
    [
        None,

        [],

        {
            "tables": None
        },

        {
            "tables": {}
        },

        {
            "tables": "invalid"
        },

        {
            "tables": [None]
        },

        {
            "tables": [
                {"columns": None}
            ]
        },

        {
            "tables": [
                {"columns": {}}
            ]
        },

        {
            "tables": [
                {"foreign_keys": None}
            ]
        },

        {
            "tables": [
                {"foreign_keys": "invalid"}
            ]
        },

        {
            "schema_name": 123,
            "tables": []
        }
    ]
)
def test_malformed_schema_metadata(
    monkeypatch,
    api_client,
    database_schema
):

    mock_schema(
        monkeypatch,
        database_schema
    )

    response = api_client.get(
        "/api/v1/schema-summary"
    )

    assert_metadata_unavailable(response)


# =========================================
# TEST 14 — RECOVERY AFTER METADATA FAILURE
# =========================================

def test_metadata_recovery(
    monkeypatch,
    api_client
):

    valid_snapshot = SimpleNamespace(
        database_schema={
            "schema_name": "public",
            "tables": [
                {
                    "table_name": "customers",
                    "columns": [
                        {
                            "column_name": "customer_id"
                        }
                    ],
                    "foreign_keys": []
                }
            ]
        }
    )

    get_snapshot = Mock(
        side_effect=[
            RuntimeError("Temporary metadata failure"),
            valid_snapshot
        ]
    )

    monkeypatch.setattr(
        schema_summary.index_manager,
        "get_snapshot",
        get_snapshot
    )

    first_response = api_client.get(
        "/api/v1/schema-summary"
    )

    assert_metadata_unavailable(
        first_response
    )

    second_response = api_client.get(
        "/api/v1/schema-summary"
    )

    assert second_response.status_code == 200

    assert second_response.json() == {

        "database_type": "PostgreSQL",

        "schema_name": "public",

        "table_count": 1,

        "column_count": 1,

        "relationship_count": 0

    }

    assert get_snapshot.call_count == 2
