from types import SimpleNamespace

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes.schema_summary import router
from app.rag.index_manager import index_manager


# =========================================
# TEST FIXTURES
# =========================================

@pytest.fixture
def client():

    app = FastAPI()

    app.include_router(router)

    with TestClient(app) as test_client:

        yield test_client


@pytest.fixture
def mock_schema(monkeypatch):

    def configure_schema(schema):

        snapshot = SimpleNamespace(
            database_schema=schema
        )

        monkeypatch.setattr(
            index_manager,
            "get_snapshot",
            lambda: snapshot
        )

    return configure_schema


# =========================================
# TEST 1 — SUCCESSFUL API RESPONSE
# =========================================

def test_schema_summary_success(client, mock_schema):

    mock_schema({

        "schema_name": "public",

        "tables": [

            {
                "table_name": "customers",

                "columns": [
                    {"column_name": "customer_id"},
                    {"column_name": "customer_name"}
                ],

                "foreign_keys": []
            },

            {
                "table_name": "orders",

                "columns": [
                    {"column_name": "order_id"},
                    {"column_name": "customer_id"}
                ],

                "foreign_keys": [
                    {"referenced_table": "customers"}
                ]
            }

        ]

    })

    response = client.get("/api/v1/schema-summary")

    assert response.status_code == 200

    assert response.json() == {

        "database_type": "PostgreSQL",
        "schema_name": "public",
        "table_count": 2,
        "column_count": 4,
        "relationship_count": 1

    }


# =========================================
# TEST 2 — EMPTY DATABASE SCHEMA
# =========================================

def test_empty_database_schema(client, mock_schema):

    mock_schema({

        "schema_name": "public",

        "tables": []

    })

    response = client.get("/api/v1/schema-summary")

    assert response.status_code == 200

    data = response.json()

    assert data["table_count"] == 0

    assert data["column_count"] == 0

    assert data["relationship_count"] == 0


# =========================================
# TEST 3 — SINGLE TABLE
# =========================================

def test_single_table_schema(client, mock_schema):

    mock_schema({

        "schema_name": "public",

        "tables": [

            {
                "table_name": "products",

                "columns": [
                    {"column_name": "product_id"},
                    {"column_name": "product_name"},
                    {"column_name": "unit_price"}
                ],

                "foreign_keys": []
            }

        ]

    })

    response = client.get("/api/v1/schema-summary")

    assert response.status_code == 200

    data = response.json()

    assert data["table_count"] == 1

    assert data["column_count"] == 3

    assert data["relationship_count"] == 0


# =========================================
# TEST 4 — MULTIPLE RELATIONSHIPS
# =========================================

def test_multiple_relationships(client, mock_schema):

    mock_schema({

        "schema_name": "public",

        "tables": [

            {
                "table_name": "order_items",

                "columns": [
                    {"column_name": "item_id"},
                    {"column_name": "order_id"},
                    {"column_name": "product_id"}
                ],

                "foreign_keys": [
                    {"referenced_table": "orders"},
                    {"referenced_table": "products"}
                ]
            },

            {
                "table_name": "orders",

                "columns": [
                    {"column_name": "order_id"},
                    {"column_name": "customer_id"}
                ],

                "foreign_keys": [
                    {"referenced_table": "customers"}
                ]
            },

            {
                "table_name": "products",

                "columns": [
                    {"column_name": "product_id"}
                ],

                "foreign_keys": []
            },

            {
                "table_name": "customers",

                "columns": [
                    {"column_name": "customer_id"}
                ],

                "foreign_keys": []
            }

        ]

    })

    response = client.get("/api/v1/schema-summary")

    assert response.status_code == 200

    data = response.json()

    assert data["table_count"] == 4

    assert data["column_count"] == 7

    assert data["relationship_count"] == 3


# =========================================
# TEST 5 — MISSING TABLE METADATA
# =========================================

def test_missing_table_metadata(client, mock_schema):

    mock_schema({

        "schema_name": "public",

        "tables": [

            {
                "table_name": "customers"
            }

        ]

    })

    response = client.get("/api/v1/schema-summary")

    assert response.status_code == 200

    data = response.json()

    assert data["table_count"] == 1

    assert data["column_count"] == 0

    assert data["relationship_count"] == 0


# =========================================
# TEST 6 — MISSING TABLE COLLECTION
# =========================================

def test_missing_tables_collection(client, mock_schema):

    mock_schema({

        "schema_name": "public"

    })

    response = client.get("/api/v1/schema-summary")

    assert response.status_code == 200

    data = response.json()

    assert data["table_count"] == 0

    assert data["column_count"] == 0

    assert data["relationship_count"] == 0


# =========================================
# TEST 7 — DIFFERENT SCHEMA NAME
# =========================================

def test_different_schema_name(client, mock_schema):

    mock_schema({

        "schema_name": "analytics",

        "tables": []

    })

    response = client.get("/api/v1/schema-summary")

    assert response.status_code == 200

    assert response.json()["schema_name"] == "analytics"


# =========================================
# TEST 8 — DYNAMIC SCHEMA CHANGES
# =========================================

def test_dynamic_schema_changes(client, mock_schema):

    mock_schema({

        "schema_name": "public",

        "tables": []

    })

    first_response = client.get(
        "/api/v1/schema-summary"
    )

    assert first_response.status_code == 200

    assert first_response.json()["table_count"] == 0

    mock_schema({

        "schema_name": "public",

        "tables": [

            {
                "table_name": "products",

                "columns": [
                    {"column_name": "product_id"}
                ],

                "foreign_keys": []
            }

        ]

    })

    second_response = client.get(
        "/api/v1/schema-summary"
    )

    assert second_response.status_code == 200

    assert second_response.json()["table_count"] == 1

    assert second_response.json()["column_count"] == 1


# =========================================
# TEST 9 — RESPONSE FIELD RESTRICTIONS
# =========================================

def test_response_field_restrictions(client, mock_schema):

    mock_schema({

        "schema_name": "public",

        "internal_metadata": "internal-only",

        "tables": [

            {
                "table_name": "customers",

                "description": "Internal metadata",

                "columns": [
                    {"column_name": "customer_id"}
                ],

                "foreign_keys": []
            }

        ]

    })

    response = client.get("/api/v1/schema-summary")

    assert response.status_code == 200

    allowed_fields = {

        "database_type",
        "schema_name",
        "table_count",
        "column_count",
        "relationship_count"

    }

    assert set(response.json().keys()) == allowed_fields


# =========================================
# TEST 10 — UNSUPPORTED HTTP METHODS
# =========================================

@pytest.mark.parametrize(

    "method",

    ["POST", "PUT", "PATCH", "DELETE"]

)
def test_unsupported_http_methods(client, method):

    response = client.request(

        method,

        "/api/v1/schema-summary"

    )

    assert response.status_code == 405
