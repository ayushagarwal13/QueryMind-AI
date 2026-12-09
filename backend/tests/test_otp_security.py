from uuid import uuid4

import pytest

from app.security.otp_security import (
    generate_otp,
    validate_otp,
    hash_otp,
    verify_otp
)


TEST_KEY = b"a" * 32

PURPOSE = "email_verification"


def test_generate_otp():

    for _ in range(100):

        otp = generate_otp()

        assert len(otp) == 6

        assert otp.isascii()

        assert otp.isdigit()


def test_leading_zero_otp():

    assert validate_otp("000123") is True


@pytest.mark.parametrize(
    "otp",
    [
        "",
        "12345",
        "1234567",
        "abcdef",
        "123 56",
        "123456\n",
        123456,
        None
    ]
)
def test_invalid_otp(otp):

    assert validate_otp(otp) is False


def test_hash_otp():

    digest = hash_otp(
        "123456",
        uuid4(),
        PURPOSE,
        TEST_KEY
    )

    assert len(digest) == 64

    assert digest != "123456"


def test_correct_otp():

    challenge_id = uuid4()

    digest = hash_otp(
        "123456",
        challenge_id,
        PURPOSE,
        TEST_KEY
    )

    assert verify_otp(
        "123456",
        digest,
        challenge_id,
        PURPOSE,
        TEST_KEY
    ) is True


def test_incorrect_otp():

    challenge_id = uuid4()

    digest = hash_otp(
        "123456",
        challenge_id,
        PURPOSE,
        TEST_KEY
    )

    assert verify_otp(
        "654321",
        digest,
        challenge_id,
        PURPOSE,
        TEST_KEY
    ) is False


def test_different_challenge():

    digest = hash_otp(
        "123456",
        uuid4(),
        PURPOSE,
        TEST_KEY
    )

    assert verify_otp(
        "123456",
        digest,
        uuid4(),
        PURPOSE,
        TEST_KEY
    ) is False


def test_different_purpose():

    challenge_id = uuid4()

    digest = hash_otp(
        "123456",
        challenge_id,
        PURPOSE,
        TEST_KEY
    )

    assert verify_otp(
        "123456",
        digest,
        challenge_id,
        "password_reset",
        TEST_KEY
    ) is False


def test_different_secret_key():

    challenge_id = uuid4()

    digest = hash_otp(
        "123456",
        challenge_id,
        PURPOSE,
        TEST_KEY
    )

    assert verify_otp(
        "123456",
        digest,
        challenge_id,
        PURPOSE,
        b"b" * 32
    ) is False


def test_invalid_secret_key():

    with pytest.raises(ValueError):

        hash_otp(
            "123456",
            uuid4(),
            PURPOSE,
            b"short-key"
        )


def test_invalid_purpose():

    with pytest.raises(ValueError):

        hash_otp(
            "123456",
            uuid4(),
            "invalid",
            TEST_KEY
        )


def test_invalid_challenge_id():

    with pytest.raises(ValueError):

        hash_otp(
            "123456",
            "invalid-id",
            PURPOSE,
            TEST_KEY
        )


def test_invalid_stored_digest():

    assert verify_otp(
        "123456",
        "invalid-digest",
        uuid4(),
        PURPOSE,
        TEST_KEY
    ) is False


def test_hash_invalid_otp():

    with pytest.raises(ValueError):

        hash_otp(
            "123",
            uuid4(),
            PURPOSE,
            TEST_KEY
        )
