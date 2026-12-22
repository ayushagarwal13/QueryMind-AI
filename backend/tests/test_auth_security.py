import hashlib

import pytest

from app.security.password_security import (
    hash_password,
    verify_password
)

from app.security.session_security import (
    generate_session_token,
    is_valid_session_token,
    hash_session_token
)


TEST_PASSWORD = "QueryMind-Test-Password-2026"


# =========================================
# PASSWORD SECURITY TESTS
# =========================================

# TEST 1 — PASSWORD HASHING AND VERIFICATION

def test_password_hashing():

    stored_hash = hash_password(
        TEST_PASSWORD
    )

    assert stored_hash != TEST_PASSWORD

    assert stored_hash.startswith(
        "$argon2id$"
    )

    assert verify_password(
        TEST_PASSWORD,
        stored_hash
    ) is True


# TEST 2 — INCORRECT PASSWORD

def test_incorrect_password():

    stored_hash = hash_password(
        TEST_PASSWORD
    )

    assert verify_password(
        "Incorrect-Password-2026",
        stored_hash
    ) is False


# TEST 3 — RANDOM SALT GENERATION

def test_password_hash_uniqueness():

    first_hash = hash_password(
        TEST_PASSWORD
    )

    second_hash = hash_password(
        TEST_PASSWORD
    )

    assert first_hash != second_hash

    assert verify_password(
        TEST_PASSWORD,
        first_hash
    )

    assert verify_password(
        TEST_PASSWORD,
        second_hash
    )


# TESTS 4-7 — INVALID PASSWORDS

@pytest.mark.parametrize(
    "password",
    [
        "",
        "short",
        "a" * 129,
        12345,
        "abcd123!",
        "ABCD123!",
        "Abcdefg!",
        "Abcdef12",
        "Abcd123 "
    ]
)
def test_invalid_password(password):

    with pytest.raises(ValueError):

        hash_password(password)


@pytest.mark.parametrize(
    "password",
    [
        "Abcd12!x",
        "Aa1!" + "x" * 124
    ]
)
def test_valid_password_length_boundaries(password):

    stored_hash = hash_password(password)

    assert verify_password(password, stored_hash) is True


# TEST 8 — UNICODE AND SPACE PRESERVATION

def test_password_character_preservation():

    password = "  QueryMind-Password-2026-नमस्ते  "

    stored_hash = hash_password(password)

    assert verify_password(
        password,
        stored_hash
    ) is True

    assert verify_password(
        password.strip(),
        stored_hash
    ) is False


# TESTS 9-10 — INVALID STORED HASHES

@pytest.mark.parametrize(
    "stored_hash",
    [
        "invalid-hash",
        "$argon2id$invalid"
    ]
)
def test_invalid_stored_hash(stored_hash):

    assert verify_password(
        TEST_PASSWORD,
        stored_hash
    ) is False


# TEST 11 — EXCESSIVELY LONG LOGIN PASSWORD

def test_oversized_login_password():

    stored_hash = hash_password(
        TEST_PASSWORD
    )

    assert verify_password(
        "a" * 129,
        stored_hash
    ) is False


# =========================================
# SESSION SECURITY TESTS
# =========================================

# TEST 12 — TOKEN FORMAT AND UNIQUENESS

def test_session_token_generation():

    tokens = [
        generate_session_token()
        for _ in range(100)
    ]

    assert len(set(tokens)) == 100

    for token in tokens:

        assert len(token) == 43

        assert is_valid_session_token(
            token
        ) is True


# TEST 13 — SESSION TOKEN HASHING

def test_session_token_hashing():

    token = generate_session_token()

    token_hash = hash_session_token(token)

    expected_hash = hashlib.sha256(
        token.encode("ascii")
    ).hexdigest()

    assert token_hash == expected_hash

    assert len(token_hash) == 64

    assert token_hash != token

    assert hash_session_token(token) == token_hash


# TESTS 14-16 — INVALID SESSION TOKENS

@pytest.mark.parametrize(
    "token",
    [
        "",
        "a" * 42,
        "!" * 43
    ]
)
def test_invalid_session_token(token):

    assert is_valid_session_token(
        token
    ) is False

    with pytest.raises(ValueError):

        hash_session_token(token)
