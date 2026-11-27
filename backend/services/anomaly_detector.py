"""
Anomaly Detector – Isolation Forest ML model for user behaviour analysis.

Implements the AI-Based Monitoring & Detection layer:
  Activity Metadata → Feature Extraction → Isolation Forest → Anomaly Score → Security Decision

Features extracted per the document (Section 5, Item 3 – Intelligent Monitoring Module):
  - access_frequency:      file accesses in the current day
  - key_usage_frequency:   key operations in the current day
  - hour_of_day:           hour when the event occurred (0-23)
  - failed_login_count:    failed logins in recent window
  - unique_ips:            distinct source IPs in recent window
  - request_rate:          total requests in the last hour
"""

from datetime import datetime, timedelta, timezone

import numpy as np
from sklearn.ensemble import IsolationForest

from config import Config
from models import ActivityLog, db

# Module-level model instance (retrained periodically)
_model: IsolationForest | None = None
_feature_names = [
    "access_frequency",
    "key_usage_frequency",
    "hour_of_day",
    "failed_login_count",
    "unique_ips",
    "request_rate",
]


def _extract_features_for_log(log: ActivityLog) -> list[float]:
    """Turn a single activity log entry into a feature vector."""
    now = log.timestamp or datetime.now(timezone.utc)
    one_hour_ago = now - timedelta(hours=1)
    one_day_ago = now - timedelta(days=1)

    # Failed logins in last 24h for this user
    failed_logins = ActivityLog.query.filter(
        ActivityLog.user_id == log.user_id,
        ActivityLog.action == "failed_login",
        ActivityLog.timestamp >= one_day_ago,
    ).count()

    # Distinct IPs in last 24h
    unique_ips_query = (
        db.session.query(ActivityLog.ip_address)
        .filter(
            ActivityLog.user_id == log.user_id,
            ActivityLog.timestamp >= one_day_ago,
        )
        .distinct()
        .count()
    )

    # Total requests in last hour
    request_rate = ActivityLog.query.filter(
        ActivityLog.user_id == log.user_id,
        ActivityLog.timestamp >= one_hour_ago,
    ).count()

    return [
        float(log.file_access_count),
        float(log.key_usage_count),
        float(now.hour),
        float(failed_logins),
        float(unique_ips_query),
        float(request_rate),
    ]


def extract_features_bulk() -> tuple[np.ndarray, list[int]]:
    """Extract feature vectors from all activity logs for training.

    Returns (feature_matrix, log_ids).
    """
    logs = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(5000).all()
    if not logs:
        return np.empty((0, len(_feature_names))), []

    features = []
    log_ids = []
    for log in logs:
        features.append(_extract_features_for_log(log))
        log_ids.append(log.id)

    return np.array(features), log_ids


def train_model() -> dict:
    """Train (or retrain) the Isolation Forest model on existing activity data.

    Returns training statistics.
    """
    global _model

    X, log_ids = extract_features_bulk()
    if len(X) < 10:
        return {"status": "insufficient_data", "samples": len(X)}

    _model = IsolationForest(
        contamination=Config.ISOLATION_FOREST_CONTAMINATION,
        random_state=42,
        n_estimators=100,
    )
    _model.fit(X)

    # Score all training samples and update DB records
    scores = _model.decision_function(X)
    predictions = _model.predict(X)

    anomaly_count = 0
    for i, log_id in enumerate(log_ids):
        log = ActivityLog.query.get(log_id)
        if log:
            log.anomaly_score = float(scores[i])
            log.is_anomalous = bool(predictions[i] == -1)
            if log.is_anomalous:
                anomaly_count += 1

    db.session.commit()

    return {
        "status": "trained",
        "samples": len(X),
        "anomalies_detected": anomaly_count,
        "contamination": Config.ISOLATION_FOREST_CONTAMINATION,
    }


def analyze_single(log: ActivityLog) -> tuple[float, bool]:
    """Score a single activity log entry.

    Returns (anomaly_score, is_anomalous).
    If the model isn't trained yet, returns (0.0, False).
    """
    global _model

    if _model is None:
        return 0.0, False

    features = np.array([_extract_features_for_log(log)])
    score = float(_model.decision_function(features)[0])
    prediction = int(_model.predict(features)[0])
    is_anomalous = prediction == -1

    # Persist the scores
    log.anomaly_score = score
    log.is_anomalous = is_anomalous
    db.session.commit()

    return score, is_anomalous


def get_anomaly_summary() -> dict:
    """Return summary statistics about detected anomalies."""
    total = ActivityLog.query.count()
    anomalous = ActivityLog.query.filter_by(is_anomalous=True).count()
    recent_anomalies = (
        ActivityLog.query.filter_by(is_anomalous=True)
        .order_by(ActivityLog.timestamp.desc())
        .limit(10)
        .all()
    )
    return {
        "total_events": total,
        "anomalous_events": anomalous,
        "anomaly_rate": round(anomalous / total * 100, 2) if total > 0 else 0,
        "model_loaded": _model is not None,
        "recent_anomalies": [a.to_dict() for a in recent_anomalies],
    }
