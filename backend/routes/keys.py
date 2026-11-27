"""Encryption key management routes."""

from flask import Blueprint, g, jsonify

from services.activity_monitor import log_activity
from services.key_management_service import get_key_history, get_user_keys, rotate_key
from utils.decorators import login_required

keys_bp = Blueprint("keys", __name__, url_prefix="/api/keys")


@keys_bp.route("", methods=["GET"])
@login_required
def list_keys():
    """List all encryption keys for the current user."""
    keys = get_user_keys(g.current_user_id)
    log_activity(g.current_user_id, "key_access")
    return jsonify({"keys": [k.to_dict() for k in keys]}), 200


@keys_bp.route("/<int:key_id>/rotate", methods=["POST"])
@login_required
def rotate(key_id):
    """Manually trigger key rotation for a specific key."""
    from models import EncryptionKey

    key = EncryptionKey.query.get(key_id)
    if not key:
        return jsonify({"error": "Key not found"}), 404
    if key.user_id != g.current_user_id and g.current_user_role != "admin":
        return jsonify({"error": "Access denied"}), 403
    if key.status != "active":
        return jsonify({"error": "Only active keys can be rotated"}), 400

    new_key = rotate_key(key_id)
    log_activity(g.current_user_id, "key_rotate")

    return jsonify({
        "message": "Key rotated successfully",
        "old_key_id": key_id,
        "new_key": new_key.to_dict(),
    }), 200


@keys_bp.route("/<int:key_id>/history", methods=["GET"])
@login_required
def history(key_id):
    """Get the version history for a key (walks the chain)."""
    from models import EncryptionKey

    key = EncryptionKey.query.get(key_id)
    if not key:
        return jsonify({"error": "Key not found"}), 404
    if key.user_id != g.current_user_id and g.current_user_role != "admin":
        return jsonify({"error": "Access denied"}), 403

    chain = get_key_history(key_id)
    return jsonify({"history": chain}), 200
