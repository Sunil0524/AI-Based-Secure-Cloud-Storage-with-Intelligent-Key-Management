import datetime

import jwt

from config import Config

# In-memory blacklist for revoked tokens (prototype scope)
_blacklisted_tokens: set[str] = set()


def create_access_token(user_id: int, role: str) -> str:
    """Create a signed JWT containing the user's id and role."""
    payload = {
        "user_id": user_id,
        "role": role,
        "exp": datetime.datetime.now(datetime.timezone.utc)
        + datetime.timedelta(seconds=Config.JWT_ACCESS_TOKEN_EXPIRES),
        "iat": datetime.datetime.now(datetime.timezone.utc),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def decode_access_token(token: str) -> dict | None:
    """Decode and verify a JWT. Returns the payload or None."""
    if token in _blacklisted_tokens:
        return None
    try:
        return jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=["HS256"])
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None


def blacklist_token(token: str) -> None:
    """Add a token to the revocation blacklist."""
    _blacklisted_tokens.add(token)


def blacklist_all_for_info() -> set[str]:
    """Return current blacklist (for debugging only)."""
    return _blacklisted_tokens
