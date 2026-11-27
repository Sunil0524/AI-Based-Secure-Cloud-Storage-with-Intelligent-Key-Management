"""Admin routes – user management and system-wide stats."""

from flask import Blueprint, jsonify, request

from models import User, db
from utils.decorators import admin_required, login_required

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.route("/users", methods=["GET"])
@login_required
@admin_required
def list_users():
    """List all users in the system."""
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200


@admin_bp.route("/users/<int:user_id>/status", methods=["PATCH"])
@login_required
@admin_required
def update_user_status(user_id):
    """Suspend, activate, or revoke a user account."""
    data = request.get_json() or {}
    new_status = data.get("status")

    if new_status not in ("active", "suspended", "revoked"):
        return jsonify({"error": "Status must be 'active', 'suspended', or 'revoked'"}), 400

    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    user.status = new_status
    db.session.commit()

    return jsonify({"user": user.to_dict(), "message": f"User status updated to {new_status}"}), 200


@admin_bp.route("/stats", methods=["GET"])
@login_required
@admin_required
def system_stats():
    """Return system-wide statistics."""
    from models import ActivityLog, EncryptionKey, File, SecurityAlert

    return jsonify({
        "total_users": User.query.count(),
        "active_users": User.query.filter_by(status="active").count(),
        "suspended_users": User.query.filter_by(status="suspended").count(),
        "total_files": File.query.count(),
        "total_keys": EncryptionKey.query.count(),
        "active_keys": EncryptionKey.query.filter_by(status="active").count(),
        "rotated_keys": EncryptionKey.query.filter_by(status="rotated").count(),
        "revoked_keys": EncryptionKey.query.filter_by(status="revoked").count(),
        "total_alerts": SecurityAlert.query.count(),
        "active_alerts": SecurityAlert.query.filter_by(status="active").count(),
        "total_events": ActivityLog.query.count(),
        "anomalous_events": ActivityLog.query.filter_by(is_anomalous=True).count(),
    }), 200
