from unittest.mock import Mock

import pytest

from pydantic import SecretStr

from app.db import app_connection


@pytest.fixture(autouse=True)
def isolate_app_configuration(monkeypatch):

    settings = app_connection.settings

    configuration = {
        "APP_DB_HOST": "127.0.0.1",
        "APP_DB_PORT": 5432,
        "APP_DB_NAME": "querymind_app_db",
        "APP_DB_USER": "querymind_app_user",
        "APP_DB_PASSWORD": SecretStr("test-password"),
        "DB_NAME": "querymind_db"
    }

    for key, value in configuration.items():

        monkeypatch.setattr(
            settings,
            key,
            value
        )

    app_connection.get_app_engine.cache_clear()

    yield

    app_connection.get_app_engine.cache_clear()


# TEST 1 — VALID CONFIGURATION

def test_valid_application_configuration():

    app_connection.validate_app_database_config()


# TESTS 2-4 — INVALID DATABASE CONFIGURATION

@pytest.mark.parametrize(
    "field,value,error_message",
    [
        (
            "APP_DB_NAME",
            "postgres",
            "Invalid application database name."
        ),
        (
            "DB_NAME",
            "querymind_app_db",
            "Application and analytical databases must be separate."
        ),
        (
            "APP_DB_USER",
            "postgres",
            "Invalid application database user."
        )
    ]
)
def test_invalid_application_configuration(
    monkeypatch,
    field,
    value,
    error_message
):

    monkeypatch.setattr(
        app_connection.settings,
        field,
        value
    )

    with pytest.raises(
        RuntimeError,
        match=error_message
    ):

        app_connection.validate_app_database_config()


# TESTS 5-7 — MISSING OR EMPTY PASSWORD

@pytest.mark.parametrize(
    "password",
    [
        None,
        SecretStr(""),
        SecretStr("   ")
    ]
)
def test_invalid_application_password(
    monkeypatch,
    password
):

    monkeypatch.setattr(
        app_connection.settings,
        "APP_DB_PASSWORD",
        password
    )

    with pytest.raises(
        RuntimeError,
        match="Application database password is missing."
    ):

        app_connection.validate_app_database_config()


# TEST 8 — ENGINE CONFIGURATION

def test_application_engine_configuration(
    monkeypatch
):

    mock_engine = Mock()

    mock_create_engine = Mock(
        return_value=mock_engine
    )

    monkeypatch.setattr(
        app_connection,
        "create_engine",
        mock_create_engine
    )

    result = app_connection.get_app_engine()

    assert result is mock_engine

    mock_create_engine.assert_called_once()

    args = mock_create_engine.call_args.args

    kwargs = mock_create_engine.call_args.kwargs

    url = args[0]

    assert url.drivername == "postgresql+psycopg"

    assert url.database == "querymind_app_db"

    assert url.username == "querymind_app_user"

    assert url.password == "test-password"

    assert url.host == "127.0.0.1"

    assert url.port == 5432

    assert kwargs["pool_size"] == 5

    assert kwargs["max_overflow"] == 5

    assert kwargs["pool_pre_ping"] is True

    assert kwargs["pool_timeout"] == 5

    assert kwargs["pool_recycle"] == 1800

    assert kwargs["hide_parameters"] is True

    assert kwargs["connect_args"] == {
        "connect_timeout": 5
    }


# TEST 9 — ENGINE REUSE

def test_application_engine_reuse(monkeypatch):

    mock_create_engine = Mock(
        return_value=Mock()
    )

    monkeypatch.setattr(
        app_connection,
        "create_engine",
        mock_create_engine
    )

    first_engine = app_connection.get_app_engine()

    second_engine = app_connection.get_app_engine()

    assert first_engine is second_engine

    mock_create_engine.assert_called_once()


# TEST 10 — ENGINE CREATION FAILURE RECOVERY

def test_engine_creation_failure_recovery(
    monkeypatch
):

    mock_engine = Mock()

    mock_create_engine = Mock(
        side_effect=[
            RuntimeError("Temporary engine failure"),
            mock_engine
        ]
    )

    monkeypatch.setattr(
        app_connection,
        "create_engine",
        mock_create_engine
    )

    with pytest.raises(RuntimeError):

        app_connection.get_app_engine()

    result = app_connection.get_app_engine()

    assert result is mock_engine

    assert mock_create_engine.call_count == 2
