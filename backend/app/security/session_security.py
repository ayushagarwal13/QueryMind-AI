import hashlib
import re
import secrets


SESSION_TOKEN_BYTES = 32


SESSION_TOKEN_PATTERN = re.compile(
    r"[A-Za-z0-9_-]{43}"
)


# =========================================
# GENERATE SECURE SESSION TOKEN
# =========================================

def generate_session_token() -> str:

    return secrets.token_urlsafe(
        SESSION_TOKEN_BYTES
    )


# =========================================
# VALIDATE SESSION TOKEN FORMAT
# =========================================

def is_valid_session_token(token: str) -> bool:

    if not isinstance(token, str):

        return False

    return (
        SESSION_TOKEN_PATTERN.fullmatch(token)
        is not None
    )


# =========================================
# HASH SESSION TOKEN
# =========================================

def hash_session_token(token: str) -> str:

    if not is_valid_session_token(token):

        raise ValueError(
            "Invalid session token."
        )

    return hashlib.sha256(
        token.encode("ascii")
    ).hexdigest()
