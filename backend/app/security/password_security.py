from string import (
    ascii_uppercase,
    ascii_lowercase,
    digits,
    punctuation
)

from argon2 import PasswordHasher, Type

from argon2.exceptions import (
    VerificationError,
    InvalidHashError
)


MIN_PASSWORD_LENGTH = 8

MAX_PASSWORD_LENGTH = 128


password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=1,
    hash_len=32,
    salt_len=16,
    type=Type.ID
)


# =========================================
# PASSWORD VALIDATION
# =========================================

def validate_password(password: str) -> None:

    if not isinstance(password, str):

        raise ValueError(
            "Password must be a string."
        )

    if len(password) < MIN_PASSWORD_LENGTH:

        raise ValueError(
            f"Password must contain at least "
            f"{MIN_PASSWORD_LENGTH} characters."
        )

    if len(password) > MAX_PASSWORD_LENGTH:

        raise ValueError(
            f"Password must not exceed "
            f"{MAX_PASSWORD_LENGTH} characters."
        )

    if not any(
        character in ascii_uppercase
        for character in password
    ):

        raise ValueError(
            "Password must contain at least "
            "one uppercase letter."
        )

    if not any(
        character in ascii_lowercase
        for character in password
    ):

        raise ValueError(
            "Password must contain at least "
            "one lowercase letter."
        )

    if not any(
        character in digits
        for character in password
    ):

        raise ValueError(
            "Password must contain at least "
            "one number."
        )

    if not any(
        character in punctuation
        for character in password
    ):

        raise ValueError(
            "Password must contain at least "
            "one special character."
        )


# =========================================
# PASSWORD HASHING
# =========================================

def hash_password(password: str) -> str:

    validate_password(password)

    return password_hasher.hash(password)


# =========================================
# PASSWORD VERIFICATION
# =========================================

def verify_password(
    password: str,
    stored_hash: str
) -> bool:

    if not isinstance(password, str):

        return False

    if not password or len(password) > MAX_PASSWORD_LENGTH:

        return False

    if not isinstance(stored_hash, str):

        return False

    if not stored_hash.startswith("$argon2id$"):

        return False

    try:

        return password_hasher.verify(
            stored_hash,
            password
        )

    except (VerificationError, InvalidHashError):

        return False
