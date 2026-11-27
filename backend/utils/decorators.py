from functools import wraps

from flask import g, jsonify, request

from utils.jwt_helper import decode_access_token


def login_required(f):
    """Decorator that enforces a valid JWT on the request."""

    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid authorization header"}), 401

        token = auth_header.split(" ", 1)[1]
        payload = decode_access_token(token)
        if payload is None:
            return jsonify({"error": "Invalid or expired token"}), 401

        # Attach user info to Flask's request-scoped g object
        g.current_user_id = payload["user_id"]
        g.current_user_role = payload["role"]
        g.current_token = token
        return f(*args, **kwargs)

    return decorated


def admin_required(f):
    """Decorator that enforces admin role (must be used after @login_required)."""

    @wraps(f)
    def decorated(*args, **kwargs):
        if getattr(g, "current_user_role", None) != "admin":
            return jsonify({"error": "Admin access required"}), 403
        return f(*args, **kwargs)

    return decorated
