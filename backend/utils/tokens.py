import secrets
from datetime import datetime, timedelta, timezone
from functools import cache, wraps
import jwt
from flask import jsonify, request
import config
from storage import store

ALGORITHM = "HS256"

# Every token purpose, with the error returned when such a token is missing or expired.
INVALID_TOKEN_ERRORS = {
    "enroll": "Invalid or expired enrollment token.",
    "pending": "Invalid or expired login. Sign in again.",
    "session": "Not signed in.",
}


@cache
def secret() -> str:
    """JWT_SECRET if set. Otherwise one generated the first time and kept in the database,
    so tokens stay valid after a restart. Read on first use, not at import."""
    return config.JWT_SECRET or store.get_or_create_setting("jwt_secret", lambda: secrets.token_hex(32))


def create_token(user_id: str, purpose: str, minutes: int) -> str:
    assert purpose in INVALID_TOKEN_ERRORS, purpose
    payload = {
        "sub": user_id,
        "purpose": purpose,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, secret(), algorithm=ALGORITHM)


def decode_token(token: str, expected_purpose: str):
    """Returns the user id if the token is valid, otherwise None."""
    try:
        payload = jwt.decode(token, secret(), algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
    if payload.get("purpose") != expected_purpose:
        return None
    return payload["sub"]


def bearer_token() -> str:
    """The token from an 'Authorization: Bearer <token>' header, or ''."""
    header = request.headers.get("Authorization", "")
    return header[7:] if header.startswith("Bearer ") else ""


def requires_token(purpose: str):
    """Route decorator: rejects the request with 401 unless it carries a valid token
    of this purpose, and passes the token's user id to the route."""
    error = INVALID_TOKEN_ERRORS[purpose]  # a mistyped purpose fails at import

    def decorate(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user_id = decode_token(bearer_token(), purpose)
            if not user_id:
                return jsonify({"error": error}), 401
            return view(user_id, *args, **kwargs)
        return wrapper
    return decorate
