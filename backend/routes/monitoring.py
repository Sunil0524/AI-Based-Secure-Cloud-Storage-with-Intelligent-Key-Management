"""Monitoring & anomaly detection routes."""

from flask import Blueprint, g, jsonify

from models import ActivityLog
from services.activity_monitor import get_all_activity, get_user_activity
from services.anomaly_detector import get_anomaly_summary, train_model
from utils.decorators import admin_required, login_required

monitoring_bp = Blueprint("monitoring", __name__, url_prefix="/api/monitoring")


@monitoring_bp.route("/activity", methods=["GET"])
@login_required
def activity():
    """Get activity logs – users see their own, admins see all."""
    if g.current_user_role == "admin":
        logs = get_all_activity(limit=200)
    else:
        logs = get_user_activity(g.current_user_id, limit=100)
    return jsonify({"activity": [l.to_dict() for l in logs]}), 200


@monitoring_bp.route("/anomalies", methods=["GET"])
@login_required
def anomalies():
    """Return anomaly detection summary and recent anomalous events."""
    summary = get_anomaly_summary()
    return jsonify(summary), 200


@monitoring_bp.route("/analyze", methods=["POST"])
@login_required
@admin_required
def analyze():
    """Trigger Isolation Forest model training / re-training (admin only)."""
    result = train_model()
    return jsonify(result), 200


@monitoring_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard():
    """Return aggregated dashboard statistics."""
    from models import EncryptionKey, File, SecurityAlert, User

    if g.current_user_role == "admin":
        file_count = File.query.count()
        key_count = EncryptionKey.query.filter_by(status="active").count()
        alert_count = SecurityAlert.query.filter_by(status="active").count()
        user_count = User.query.count()
        total_events = ActivityLog.query.count()
        anomalous_events = ActivityLog.query.filter_by(is_anomalous=True).count()
    else:
        uid = g.current_user_id
        file_count = File.query.filter_by(owner_id=uid).count()
        key_count = EncryptionKey.query.filter_by(user_id=uid, status="active").count()
        alert_count = SecurityAlert.query.filter_by(user_id=uid, status="active").count()
        user_count = None
        total_events = ActivityLog.query.filter_by(user_id=uid).count()
        anomalous_events = ActivityLog.query.filter_by(user_id=uid, is_anomalous=True).count()

    recent_activity = (
        ActivityLog.query
        .filter(True if g.current_user_role == "admin" else ActivityLog.user_id == g.current_user_id)
        .order_by(ActivityLog.timestamp.desc())
        .limit(10)
        .all()
    )

    return jsonify({
        "file_count": file_count,
        "key_count": key_count,
        "alert_count": alert_count,
        "user_count": user_count,
        "total_events": total_events,
        "anomalous_events": anomalous_events,
        "anomaly_rate": round(anomalous_events / total_events * 100, 2) if total_events > 0 else 0,
        "recent_activity": [a.to_dict() for a in recent_activity],
    }), 200
