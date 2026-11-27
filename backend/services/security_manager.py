"""
Security Manager – automated threat response orchestration.

Implements the Automated Security Response layer from the architecture:
  Suspicious Activity → Threat Detected → Revoke Access → Rotate Key → Update Key Management

Response levels (from document Section 5, Item 5):
  - HIGH / CRITICAL  → revoke access + suspend user + rotate keys + alert
  - MEDIUM           → generate warning alert + flag for admin review
  - LOW              → log only
"""

from datetime import datetime, timezone

from models import ActivityLog, EncryptionKey, SecurityAlert, User, db
from services.key_management_service import rotate_key
from utils.jwt_helper import blacklist_token


def classify_severity(anomaly_score: float) -> str:
    """Map an anomaly score to a severity level.

    More negative scores (from Isolation Forest decision_function) are more anomalous.
    """
    if anomaly_score < -0.5:
        return "critical"
    elif anomaly_score < -0.3:
        return "high"
    elif anomaly_score < -0.1:
        return "medium"
    else:
        return "low"


def create_alert(
    user_id: int,
    severity: str,
    message: str,
    activity_log_id: int | None = None,
    response_action: str | None = None,
) -> SecurityAlert:
    """Create and persist a security alert."""
    alert = SecurityAlert(
        severity=severity,
        message=message,
        timestamp=datetime.now(timezone.utc),
        status="active",
        user_id=user_id,
        activity_log_id=activity_log_id,
        response_action=response_action,
    )
    db.session.add(alert)
    db.session.commit()
    return alert


def respond_to_threat(log: ActivityLog, anomaly_score: float) -> SecurityAlert | None:
    """Execute the automated security response pipeline.

    This is the core orchestrator called when an anomaly is detected:
      1. Classify severity from the anomaly score
      2. If HIGH/CRITICAL:
         a. Suspend the user account
         b. Rotate all active encryption keys for that user
         c. Create a critical/high alert
      3. If MEDIUM:
         a. Create a warning alert for admin review
      4. If LOW:
         a. No action (below threshold)
    """
    severity = classify_severity(anomaly_score)

    if severity in ("critical", "high"):
        # Revoke access: suspend user
        user = User.query.get(log.user_id)
        actions_taken = []

        if user:
            user.status = "suspended"
            actions_taken.append(f"User {user.email} suspended")

        # Rotate all active keys for the user
        active_keys = EncryptionKey.query.filter_by(
            user_id=log.user_id, status="active"
        ).all()
        for key in active_keys:
            try:
                rotate_key(key.id)
                actions_taken.append(f"Key #{key.id} (v{key.key_version}) rotated")
            except Exception as e:
                actions_taken.append(f"Key #{key.id} rotation failed: {str(e)}")

        response_action = "; ".join(actions_taken)
        alert = create_alert(
            user_id=log.user_id,
            severity=severity,
            message=(
                f"Anomalous activity detected (score: {anomaly_score:.4f}). "
                f"Action: {log.action} from IP {log.ip_address}. "
                f"Automated response: access revoked, keys rotated."
            ),
            activity_log_id=log.id,
            response_action=response_action,
        )
        db.session.commit()
        return alert

    elif severity == "medium":
        alert = create_alert(
            user_id=log.user_id,
            severity=severity,
            message=(
                f"Suspicious activity detected (score: {anomaly_score:.4f}). "
                f"Action: {log.action} from IP {log.ip_address}. "
                f"Flagged for admin review."
            ),
            activity_log_id=log.id,
            response_action="Flagged for admin review",
        )
        return alert

    # LOW severity – no alert needed
    return None


def get_alerts(user_id: int | None = None, status: str | None = None, limit: int = 50) -> list[SecurityAlert]:
    """Retrieve security alerts with optional filters."""
    query = SecurityAlert.query
    if user_id is not None:
        query = query.filter_by(user_id=user_id)
    if status is not None:
        query = query.filter_by(status=status)
    return query.order_by(SecurityAlert.timestamp.desc()).limit(limit).all()


def resolve_alert(alert_id: int) -> SecurityAlert | None:
    """Mark an alert as resolved."""
    alert = SecurityAlert.query.get(alert_id)
    if alert:
        alert.status = "resolved"
        db.session.commit()
    return alert


def acknowledge_alert(alert_id: int) -> SecurityAlert | None:
    """Mark an alert as acknowledged."""
    alert = SecurityAlert.query.get(alert_id)
    if alert:
        alert.status = "acknowledged"
        db.session.commit()
    return alert
