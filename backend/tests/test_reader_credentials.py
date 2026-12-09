from unittest.mock import Mock

import pytest

from pydantic import SecretStr

from app.db import readonly_connection


ENV_NAME = "QUERYMIND_READER_PASSWORD"


@pytest.fixture(autouse=True)
def isolate_credentials(monkeypatch):

    monkeypatch.delenv(
        ENV_NAME,
        raising=False
    )

    monkeypatch.setattr(
        readonly_connection.settings,
        ENV_NAME,
        None
    )

    readonly_connection.get_reader_engine.cache_clear()

    yield

    readonly_connection.get_reader_engine.cache_clear()


# =========================================
# TEST 1 — SETTINGS PASSWORD LOADING
# =========================================

def test_password_from_settings(monkeypatch):

    monkeypatch.setattr(
        readonly_connection.settings,
        ENV_NAME,
        SecretStr("test-settings-password")
    )

    assert readonly_connection.get_reader_password() == (
        "test-settings-password"
    )


# =========================================
# TEST 2 — ENVIRONMENT VARIABLE LOADING
# =========================================

def test_password_from_environment(monkeypatch):

    monkeypatch.setenv(
        ENV_NAME,
        "test-environment-password"
    )

    assert readonly_connection.get_reader_password() == (
        "test-environment-password"
    )


# =========================================
# TEST 3 — ENVIRONMENT VARIABLE PRIORITY
# =========================================

def test_environment_variable_priority(monkeypatch):

    monkeypatch.setattr(
        readonly_connection.settings,
        ENV_NAME,
        SecretStr("settings-password")
    )

    monkeypatch.setenv(
        ENV_NAME,
        "environment-password"
    )

    assert readonly_connection.get_reader_password() == (
        "environment-password"
    )


# =========================================
# TEST 4 — MISSING CREDENTIALS
# =========================================

def test_missing_reader_password():

    with pytest.raises(
        RuntimeError,
        match="Reader database password is missing"
    ):

        readonly_connection.get_reader_password()


# =========================================
# TESTS 5-6 — INVALID SETTINGS PASSWORD
# =========================================

@pytest.mark.parametrize(
    "password",
    ["", "   "]
)
def test_invalid_settings_password(
    monkeypatch,
    password
):

    monkeypatch.setattr(
        readonly_connection.settings,
        ENV_NAME,
        SecretStr(password)
    )

    with pytest.raises(
        RuntimeError,
        match="Reader database password is missing"
    ):

        readonly_connection.get_reader_password()


# =========================================
# TESTS 7-8 — INVALID ENVIRONMENT PASSWORD
# =========================================

@pytest.mark.parametrize(
    "password",
    ["", "   "]
)
def test_invalid_environment_password(
    monkeypatch,
    password
):

    monkeypatch.setattr(
        readonly_connection.settings,
        ENV_NAME,
        SecretStr("valid-settings-password")
    )

    monkeypatch.setenv(
        ENV_NAME,
        password
    )

    with pytest.raises(
        RuntimeError,
        match="Reader database password is missing"
    ):

        readonly_connection.get_reader_password()


# =========================================
# TEST 9 — PASSWORD CHARACTER PRESERVATION
# =========================================

def test_special_password_characters(monkeypatch):

    password = "Test@Password:#123%"

    monkeypatch.setenv(
        ENV_NAME,
        password
    )

    assert (
        readonly_connection.get_reader_password()
        == password
    )


# =========================================
# TEST 10 — READER ENGINE CONFIGURATION
# =========================================

def test_reader_engine_configuration(monkeypatch):

    monkeypatch.setenv(
        ENV_NAME,
        "test-reader-password"
    )

    mock_engine = Mock()

    mock_create_engine = Mock(
        return_value=mock_engine
    )

    monkeypatch.setattr(
        readonly_connection,
        "create_engine",
        mock_create_engine
    )

    result = readonly_connection.get_reader_engine()

    assert result is mock_engine

    mock_create_engine.assert_called_once()

    args = mock_create_engine.call_args.args

    kwargs = mock_create_engine.call_args.kwargs

    reader_url = args[0]

    assert reader_url.username == "querymind_reader"

    assert reader_url.password == "test-reader-password"

    assert kwargs["pool_size"] == 5

    assert kwargs["max_overflow"] == 5

    assert kwargs["pool_pre_ping"] is True

    assert kwargs["pool_timeout"] == 5

    assert kwargs["hide_parameters"] is True

    assert kwargs["connect_args"] == {
        "connect_timeout": 5
    }


# =========================================
# TEST 11 — CONNECTION POOL REUSE
# =========================================

def test_reader_engine_reuse(monkeypatch):

    monkeypatch.setenv(
        ENV_NAME,
        "test-reader-password"
    )

    mock_create_engine = Mock(
        return_value=Mock()
    )

    monkeypatch.setattr(
        readonly_connection,
        "create_engine",
        mock_create_engine
    )

    first = readonly_connection.get_reader_engine()

    second = readonly_connection.get_reader_engine()

    assert first is second

    mock_create_engine.assert_called_once()


# =========================================
# TEST 12 — PASSWORD MASKING
# =========================================

def test_password_masking(monkeypatch):

    password = "test-private-password"

    monkeypatch.setattr(
        readonly_connection.settings,
        ENV_NAME,
        SecretStr(password)
    )

    configured_password = (
        readonly_connection.settings
        .QUERYMIND_READER_PASSWORD
    )

    assert password not in str(configured_password)

    assert password not in repr(configured_password)

    assert configured_password.get_secret_value() == (
        password
    )
