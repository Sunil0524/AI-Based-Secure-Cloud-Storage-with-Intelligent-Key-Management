from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    """User account model – maps to the User class in the class diagram."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default="user")  # user | admin
    status = db.Column(db.String(20), default="active")  # active | suspended | revoked
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    files = db.relationship("File", backref="owner", lazy=True)
    keys = db.relationship("EncryptionKey", backref="user", lazy=True)
    activity_logs = db.relationship("ActivityLog", backref="user", lazy=True)
    alerts = db.relationship("SecurityAlert", backref="user", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class File(db.Model):
    """Encrypted file metadata – maps to the File class in the class diagram."""

    __tablename__ = "files"

    id = db.Column(db.Integer, primary_key=True)
    file_name = db.Column(db.String(256), nullable=False)  # stored name (UUID)
    original_name = db.Column(db.String(256), nullable=False)  # user-visible name
    file_size = db.Column(db.BigInteger, nullable=False)
    upload_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    encryption_status = db.Column(db.Boolean, default=True)
    storage_path = db.Column(db.String(512), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    key_id = db.Column(db.Integer, db.ForeignKey("encryption_keys.id"), nullable=False)

    key = db.relationship("EncryptionKey", backref="files")

    def to_dict(self):
        return {
            "id": self.id,
            "file_name": self.file_name,
            "original_name": self.original_name,
            "file_size": self.file_size,
            "upload_date": self.upload_date.isoformat() if self.upload_date else None,
            "encryption_status": self.encryption_status,
            "owner_id": self.owner_id,
            "key_id": self.key_id,
        }


class EncryptionKey(db.Model):
    """Cryptographic key record – maps to the Key class in the class diagram."""

    __tablename__ = "encryption_keys"

    id = db.Column(db.Integer, primary_key=True)
    key_value = db.Column(db.LargeBinary, nullable=False)  # encrypted with master key
    iv = db.Column(db.LargeBinary, nullable=False)  # IV used for master-key encryption
    tag = db.Column(db.LargeBinary, nullable=False)  # GCM auth tag
    key_version = db.Column(db.Integer, default=1)
    algorithm = db.Column(db.String(20), default="AES-256-GCM")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    expiry_date = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), default="active")  # active | rotated | revoked
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    previous_key_id = db.Column(db.Integer, db.ForeignKey("encryption_keys.id"), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "key_version": self.key_version,
            "algorithm": self.algorithm,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "status": self.status,
            "user_id": self.user_id,
            "previous_key_id": self.previous_key_id,
        }


class ActivityLog(db.Model):
    """Access-event record – maps to the ActivityLog class in the class diagram."""

    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    action = db.Column(db.String(50), nullable=False)  # login, upload, download, key_access, etc.
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    ip_address = db.Column(db.String(50), nullable=True)
    device = db.Column(db.String(256), nullable=True)
    file_access_count = db.Column(db.Integer, default=0)
    key_usage_count = db.Column(db.Integer, default=0)
    anomaly_score = db.Column(db.Float, nullable=True)
    is_anomalous = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "action": self.action,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "ip_address": self.ip_address,
            "device": self.device,
            "file_access_count": self.file_access_count,
            "key_usage_count": self.key_usage_count,
            "anomaly_score": self.anomaly_score,
            "is_anomalous": self.is_anomalous,
        }


class SecurityAlert(db.Model):
    """Security alert record – maps to the SecurityAlert class in the class diagram."""

    __tablename__ = "security_alerts"

    id = db.Column(db.Integer, primary_key=True)
    severity = db.Column(db.String(20), nullable=False)  # critical | high | medium | low
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    status = db.Column(db.String(20), default="active")  # active | acknowledged | resolved
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    activity_log_id = db.Column(db.Integer, db.ForeignKey("activity_logs.id"), nullable=True)
    response_action = db.Column(db.Text, nullable=True)

    activity_log = db.relationship("ActivityLog", backref="alerts")

    def to_dict(self):
        return {
            "id": self.id,
            "severity": self.severity,
            "message": self.message,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "status": self.status,
            "user_id": self.user_id,
            "activity_log_id": self.activity_log_id,
            "response_action": self.response_action,
        }
