from unittest.mock import Mock

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import configuration

from app.config import settings

from app.rag import embedding_service


CONFIGURATION_ENDPOINT = "/api/v1/configuration"


# =========================================
# TEST FIXTURE
# =========================================

@pytest.fixture
def client():

    app = FastAPI()

    app.include_router(configuration.router)

    with TestClient(app) as test_client:

        yield test_client


# =========================================
# TEST 1 — SUCCESSFUL API RESPONSE
# =========================================

def test_configuration_endpoint(client):

    response = client.get(
        CONFIGURATION_ENDPOINT
    )

    assert response.status_code == 200

    assert response.json() == {

        "llm_provider": "NVIDIA",

        "llm_model": settings.NVIDIA_MODEL,

        "embedding_model": embedding_service.MODEL_NAME

    }


# =========================================
# TEST 2 — DYNAMIC LLM CONFIGURATION
# =========================================

def test_dynamic_llm_model(client, monkeypatch):

    monkeypatch.setattr(

        settings,

        "NVIDIA_MODEL",

        "test/alternative-llm"

    )

    response = client.get(
        CONFIGURATION_ENDPOINT
    )

    assert response.status_code == 200

    assert response.json()["llm_model"] == (
        "test/alternative-llm"
    )


# =========================================
# TEST 3 — DYNAMIC EMBEDDING CONFIGURATION
# =========================================

def test_dynamic_embedding_model(
    client,
    monkeypatch
):

    monkeypatch.setattr(

        embedding_service,

        "MODEL_NAME",

        "test/alternative-embedding"

    )

    response = client.get(
        CONFIGURATION_ENDPOINT
    )

    assert response.status_code == 200

    assert response.json()["embedding_model"] == (
        "test/alternative-embedding"
    )


# =========================================
# TEST 4 — RESPONSE FIELD RESTRICTION
# =========================================

def test_configuration_response_fields(client):

    response = client.get(
        CONFIGURATION_ENDPOINT
    )

    assert response.status_code == 200

    assert set(response.json().keys()) == {

        "llm_provider",

        "llm_model",

        "embedding_model"

    }


# =========================================
# TEST 5 — SECRET INFORMATION PROTECTION
# =========================================

def test_secrets_not_exposed(client, monkeypatch):

    from pydantic import SecretStr

    test_secret = "mock-private-nvidia-api-key"

    monkeypatch.setattr(

        settings,

        "NVIDIA_API_KEY",

        SecretStr(test_secret)

    )

    response = client.get(
        CONFIGURATION_ENDPOINT
    )

    assert response.status_code == 200

    assert test_secret not in response.text

    assert "NVIDIA_API_KEY" not in response.json()

    assert "password" not in response.text.lower()

    assert "api_key" not in response.text.lower()

    assert "database_url" not in response.text.lower()


# =========================================
# TEST 6 — NO EMBEDDING MODEL LOADING
# =========================================

def test_configuration_without_model_loading(
    client,
    monkeypatch
):

    mock_model = Mock(

        side_effect=AssertionError(
            "Embedding model must not be loaded."
        )

    )

    monkeypatch.setattr(

        embedding_service,

        "get_embedding_model",

        mock_model

    )

    response = client.get(
        CONFIGURATION_ENDPOINT
    )

    assert response.status_code == 200

    mock_model.assert_not_called()


# =========================================
# TEST 7 — NO EMBEDDING GENERATION
# =========================================

def test_configuration_without_embeddings(
    client,
    monkeypatch
):

    mock_generate = Mock(

        side_effect=AssertionError(
            "Embeddings must not be generated."
        )

    )

    monkeypatch.setattr(

        embedding_service,

        "generate_embeddings",

        mock_generate

    )

    response = client.get(
        CONFIGURATION_ENDPOINT
    )

    assert response.status_code == 200

    mock_generate.assert_not_called()


# =========================================
# TEST 8 — RESPONSE DATA TYPES
# =========================================

def test_configuration_data_types(client):

    response = client.get(
        CONFIGURATION_ENDPOINT
    )

    assert response.status_code == 200

    for value in response.json().values():

        assert isinstance(value, str)

        assert value.strip()


# =========================================
# TESTS 9-12 — UNSUPPORTED HTTP METHODS
# =========================================

@pytest.mark.parametrize(

    "method",

    ["POST", "PUT", "PATCH", "DELETE"]

)
def test_unsupported_configuration_methods(
    client,
    method
):

    response = client.request(

        method,

        CONFIGURATION_ENDPOINT

    )

    assert response.status_code == 405
