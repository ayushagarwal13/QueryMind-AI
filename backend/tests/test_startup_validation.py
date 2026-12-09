from unittest.mock import MagicMock

import pytest

from app.db import startup_validation

from app.db.startup_validation import (
    DatabaseStartupError,
    validate_reader_connection
)


# =========================================
# MOCK DATABASE CONNECTION
# =========================================

@pytest.fixture
def mock_database(monkeypatch):

    engine = MagicMock()

    connection = (
        engine.connect.return_value
        .__enter__.return_value
    )

    connection.execute.return_value.one.return_value = (
        "querymind_reader",
        "on",
        "on"
    )

    monkeypatch.setattr(
        startup_validation,
        "get_reader_engine",
        lambda: engine
    )

    return engine, connection


# =========================================
# TEST 1 — SUCCESSFUL VALIDATION
# =========================================

def test_successful_reader_validation(
    mock_database
):

    engine, connection = mock_database

    validate_reader_connection()

    engine.connect.assert_called_once()

    assert connection.execute.call_count == 2

    engine.connect.return_value.__exit__.assert_called_once()


# =========================================
# TEST 2 — INCORRECT DATABASE USER
# =========================================

def test_incorrect_reader_user(
    mock_database
):

    _, connection = mock_database

    connection.execute.return_value.one.return_value = (
        "postgres",
        "on",
        "on"
    )

    with pytest.raises(
        DatabaseStartupError,
        match="Unexpected reader database user"
    ):

        validate_reader_connection()

    assert connection.execute.call_count == 1


# =========================================
# TESTS 3-5 — INVALID READ-ONLY CONFIGURATION
# =========================================

@pytest.mark.parametrize(
    "readonly,default_readonly",
    [
        ("off", "on"),
        ("on", "off"),
        ("off", "off")
    ]
)
def test_invalid_readonly_configuration(
    mock_database,
    readonly,
    default_readonly
):

    _, connection = mock_database

    connection.execute.return_value.one.return_value = (
        "querymind_reader",
        readonly,
        default_readonly
    )

    with pytest.raises(
        DatabaseStartupError,
        match="Reader database connection is not read-only"
    ):

        validate_reader_connection()

    assert connection.execute.call_count == 1


# =========================================
# TEST 6 — DATABASE CONNECTION FAILURE
# =========================================

def test_database_connection_failure(
    mock_database
):

    engine, _ = mock_database

    engine.connect.side_effect = RuntimeError(
        "Sensitive connection information"
    )

    with pytest.raises(DatabaseStartupError) as error:

        validate_reader_connection()

    assert str(error.value) == (
        "Reader database connection validation failed."
    )

    assert "Sensitive" not in str(error.value)


# =========================================
# TEST 7 — MISSING READER CREDENTIALS
# =========================================

def test_missing_reader_credentials(
    monkeypatch
):

    def missing_credentials():

        raise RuntimeError(
            "Reader database password is missing."
        )

    monkeypatch.setattr(
        startup_validation,
        "get_reader_engine",
        missing_credentials
    )

    with pytest.raises(
        DatabaseStartupError,
        match="Reader database connection validation failed"
    ):

        validate_reader_connection()


# =========================================
# TEST 8 — MISSING TABLE PERMISSIONS
# =========================================

def test_missing_table_permissions(
    mock_database
):

    _, connection = mock_database

    identity_result = MagicMock()

    identity_result.one.return_value = (
        "querymind_reader",
        "on",
        "on"
    )

    connection.execute.side_effect = [
        identity_result,
        RuntimeError("Permission denied")
    ]

    with pytest.raises(DatabaseStartupError) as error:

        validate_reader_connection()

    assert str(error.value) == (
        "Reader database connection validation failed."
    )

    assert connection.execute.call_count == 2


# =========================================
# TEST 9 — CONNECTION RELEASE AFTER FAILURE
# =========================================

def test_connection_released_after_failure(
    mock_database
):

    engine, connection = mock_database

    connection.execute.side_effect = RuntimeError(
        "Database failure"
    )

    with pytest.raises(DatabaseStartupError):

        validate_reader_connection()

    engine.connect.return_value.__exit__.assert_called_once()
