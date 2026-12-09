from unittest.mock import Mock

import pytest

from fastapi.testclient import TestClient

from app import main as main_module

from app.db.startup_validation import DatabaseStartupError


# =========================================
# TEST 1 — CORRECT INITIALIZATION ORDER
# =========================================

def test_startup_initialization_order(
    monkeypatch
):

    events = []

    def validate_database():

        events.append("database_validation")

    def initialize_workflow():

        events.append("workflow_initialization")

    monkeypatch.setattr(
        main_module,
        "validate_reader_connection",
        validate_database
    )

    monkeypatch.setattr(
        main_module.workflow_manager,
        "get_graph",
        initialize_workflow
    )

    with TestClient(main_module.app) as client:

        response = client.get("/health")

        assert response.status_code == 200

    assert events == [
        "database_validation",
        "workflow_initialization"
    ]


# =========================================
# TESTS 2-5 — DATABASE STARTUP FAILURES
# =========================================

@pytest.mark.parametrize(
    "error_message",
    [
        "Reader database password is missing.",

        "Reader database connection validation failed.",

        "Unexpected reader database user.",

        "Reader database connection is not read-only."
    ]
)
def test_database_failure_prevents_startup(
    monkeypatch,
    error_message
):

    validate_database = Mock(
        side_effect=DatabaseStartupError(
            error_message
        )
    )

    initialize_workflow = Mock()

    monkeypatch.setattr(
        main_module,
        "validate_reader_connection",
        validate_database
    )

    monkeypatch.setattr(
        main_module.workflow_manager,
        "get_graph",
        initialize_workflow
    )

    with pytest.raises(DatabaseStartupError) as error:

        with TestClient(main_module.app):

            pytest.fail(
                "Application started despite database failure."
            )

    assert str(error.value) == error_message

    validate_database.assert_called_once()

    initialize_workflow.assert_not_called()


# =========================================
# TEST 6 — WORKFLOW INITIALIZATION FAILURE
# =========================================

def test_workflow_failure_prevents_startup(
    monkeypatch
):

    validate_database = Mock()

    initialize_workflow = Mock(
        side_effect=RuntimeError(
            "Workflow initialization failed."
        )
    )

    monkeypatch.setattr(
        main_module,
        "validate_reader_connection",
        validate_database
    )

    monkeypatch.setattr(
        main_module.workflow_manager,
        "get_graph",
        initialize_workflow
    )

    with pytest.raises(
        RuntimeError,
        match="Workflow initialization failed"
    ):

        with TestClient(main_module.app):

            pytest.fail(
                "Application started despite workflow failure."
            )

    validate_database.assert_called_once()

    initialize_workflow.assert_called_once()


# =========================================
# TEST 7 — VALIDATION RUNS ONCE PER STARTUP
# =========================================

def test_validation_not_repeated_per_request(
    monkeypatch
):

    validate_database = Mock()

    initialize_workflow = Mock()

    monkeypatch.setattr(
        main_module,
        "validate_reader_connection",
        validate_database
    )

    monkeypatch.setattr(
        main_module.workflow_manager,
        "get_graph",
        initialize_workflow
    )

    with TestClient(main_module.app) as client:

        for _ in range(5):

            response = client.get("/health")

            assert response.status_code == 200

    validate_database.assert_called_once()

    initialize_workflow.assert_called_once()
