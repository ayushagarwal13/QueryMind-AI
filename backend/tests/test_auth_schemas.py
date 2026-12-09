from datetime import datetime, timezone
from uuid import uuid4

import pytest

from pydantic import ValidationError

from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    UserProfile
)


VALID_PASSWORD = "QueryMind-Test-Password-2026"


# TEST 1 — VALID REGISTRATION

def test_valid_registration():

    request = RegisterRequest(

        name="  Test User  ",

        email="USER@EXAMPLE.COM",

        password=f" {VALID_PASSWORD} "

    )

    assert request.name == "Test User"

    assert request.email == "user@example.com"

    assert request.password.get_secret_value() == (
        f" {VALID_PASSWORD} "
    )

    assert VALID_PASSWORD not in repr(request)


# TESTS 2-8 — INVALID REGISTRATION

@pytest.mark.parametrize(
    "changes",
    [
        {"name": "   "},

        {"name": "a" * 101},

        {"name": "Invalid\x00Name"},

        {"email": "invalid-email"},

        {"password": "short"},

        {"password": "a" * 129},

        {"is_admin": True}
    ]
)
def test_invalid_registration(changes):

    payload = {

        "name": "Test User",

        "email": "user@example.com",

        "password": VALID_PASSWORD

    }

    payload.update(changes)

    with pytest.raises(ValidationError):

        RegisterRequest.model_validate(
            payload
        )


# TEST 9 — VALID LOGIN

def test_valid_login():

    request = LoginRequest(

        email="USER@EXAMPLE.COM",

        password=f" {VALID_PASSWORD} "

    )

    assert request.email == "user@example.com"

    assert request.password.get_secret_value() == (
        f" {VALID_PASSWORD} "
    )


# TESTS 10-12 — INVALID LOGIN

@pytest.mark.parametrize(
    "changes",
    [
        {"password": ""},

        {"password": "a" * 129},

        {"role": "admin"}
    ]
)
def test_invalid_login(changes):

    payload = {

        "email": "user@example.com",

        "password": VALID_PASSWORD

    }

    payload.update(changes)

    with pytest.raises(ValidationError):

        LoginRequest.model_validate(
            payload
        )


# TEST 13 — SAFE PUBLIC USER PROFILE

def test_public_user_profile():

    profile = UserProfile(

        id=uuid4(),

        name="Test User",

        email="user@example.com",

        created_at=datetime.now(timezone.utc)

    )

    data = profile.model_dump(mode="json")

    assert set(data) == {

        "id",

        "name",

        "email",

        "created_at"

    }

    assert "password" not in data

    assert "password_hash" not in data

    assert "token" not in data
