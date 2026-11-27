"""
Activity Monitor – records every access event for anomaly detection.

Implements the Activity Monitoring component from the system architecture:
  User actions → Activity Metadata → Feature Extraction
"""

from datetime import datetime, timezone

from flask import request as flask_request

from models import ActivityLog, File, EncryptionKey, db


def log_activity(
    user_id: int,
    action: str,
    ip_address: str | None = None,
    device: str | None = None,
) -> ActivityLog:
    """Record a user action in the activity log.

    Also calculates running counts of file accesses and key usages for the user.
    """
    if ip_address is None:
        ip_address = flask_request.remote_addr or "unknown"
    if device is None:
        device = flask_request.headers.get("User-Agent", "unknown")

    # Count file accesses and key usages for this user today
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    file_access_count = (
        ActivityLog.query.filter(
            ActivityLog.user_id == user_id,
            ActivityLog.action.in_(["upload", "download"]),
            ActivityLog.timestamp >= today_start,
        ).count()
    )

    key_usage_count = (
        ActivityLog.query.filter(
            ActivityLog.user_id == user_id,
            ActivityLog.action.in_(["key_access", "key_rotate"]),
            ActivityLog.timestamp >= today_start,
        ).count()
    )

    log_entry = ActivityLog(
        user_id=user_id,
        action=action,
        timestamp=datetime.now(timezone.utc),
        ip_address=ip_address,
        device=device,
        file_access_count=file_access_count,
        key_usage_count=key_usage_count,
    )
    db.session.add(log_entry)
    db.session.commit()
    return log_entry


def get_user_activity(user_id: int, limit: int = 50) -> list[ActivityLog]:
    """Return recent activity logs for a user."""
    return (
        ActivityLog.query.filter_by(user_id=user_id)
        .order_by(ActivityLog.timestamp.desc())
        .limit(limit)
        .all()
    )


def get_all_activity(limit: int = 100) -> list[ActivityLog]:
    """Return recent activity logs across all users (admin view)."""
    return (
        ActivityLog.query.order_by(ActivityLog.timestamp.desc())
        .limit(limit)
        .all()
    )
