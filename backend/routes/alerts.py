"""Security alert routes."""

from flask import Blueprint, g, jsonify, request

from services.security_manager import acknowledge_alert, get_alerts, resolve_alert
from utils.decorators import admin_required, login_required

alerts_bp = Blueprint("alerts", __name__, url_prefix="/api/alerts")


@alerts_bp.route("", methods=["GET"])
@login_required
def list_alerts():
    """List security alerts – users see their own, admins see all."""
    status_filter = request.args.get("status")
    if g.current_user_role == "admin":
        alerts = get_alerts(status=status_filter, limit=100)
    else:
        alerts = get_alerts(user_id=g.current_user_id, status=status_filter, limit=50)
    return jsonify({"alerts": [a.to_dict() for a in alerts]}), 200


@alerts_bp.route("/<int:alert_id>", methods=["PATCH"])
@login_required
@admin_required
def update_alert(alert_id):
    """Acknowledge or resolve an alert (admin only)."""
    data = request.get_json() or {}
    new_status = data.get("status")

    if new_status == "resolved":
        alert = resolve_alert(alert_id)
    elif new_status == "acknowledged":
        alert = acknowledge_alert(alert_id)
    else:
        return jsonify({"error": "Status must be 'resolved' or 'acknowledged'"}), 400

    if not alert:
        return jsonify({"error": "Alert not found"}), 404

    return jsonify({"alert": alert.to_dict()}), 200
