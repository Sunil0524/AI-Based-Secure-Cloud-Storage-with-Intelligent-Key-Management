"""Authentication routes – register, login, logout, profile."""

from flask import Blueprint, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from models import User, db
from services.activity_monitor import log_activity
from utils.decorators import login_required
from utils.jwt_helper import blacklist_token, create_access_token

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    """Register a new user account."""
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    # Validation
    if not name or not email or not password:
        return jsonify({"error": "Name, email, and password are required"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    user = User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
        role="user",
        status="active",
    )
    db.session.add(user)
    db.session.commit()

    log_activity(user.id, "register")
    token = create_access_token(user.id, user.role)

    return jsonify({
        "message": "Registration successful",
        "token": token,
        "user": user.to_dict(),
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    """Authenticate and return a JWT."""
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, password):
        # Log the failed attempt if the user exists
        if user:
            log_activity(user.id, "failed_login")
        return jsonify({"error": "Invalid email or password"}), 401

    if user.status == "suspended":
        return jsonify({"error": "Account suspended due to security alert. Contact admin."}), 403
    if user.status == "revoked":
        return jsonify({"error": "Account has been revoked"}), 403

    log_activity(user.id, "login")
    token = create_access_token(user.id, user.role)

    return jsonify({
        "message": "Login successful",
        "token": token,
        "user": user.to_dict(),
    }), 200


@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    """Return the current user's profile."""
    user = User.query.get(g.current_user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({"user": user.to_dict()}), 200


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Revoke the current JWT."""
    blacklist_token(g.current_token)
    log_activity(g.current_user_id, "logout")
    return jsonify({"message": "Logged out successfully"}), 200
