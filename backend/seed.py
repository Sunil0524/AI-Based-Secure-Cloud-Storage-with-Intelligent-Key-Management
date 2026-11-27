"""
Seed script – populates the database with demo data so that
the Isolation Forest anomaly detection can be demonstrated immediately.

Run:  python seed.py
"""

import random
from datetime import datetime, timedelta, timezone

from werkzeug.security import generate_password_hash

from app import app
from models import ActivityLog, User, db
from services.anomaly_detector import train_model
from services.key_management_service import create_key
from services.encryption_service import save_encrypted_file, generate_file_key, encrypt_key_for_storage
from models import File, EncryptionKey
from config import Config
import os
import uuid


def seed():
    with app.app_context():
        # Skip if data already exists
        if User.query.count() > 1:
            print("Database already seeded. Skipping.")
            return

        print("Seeding demo data...")

        # ── Create demo users ──
        users = []
        demo_users = [
            ("Alice Johnson", "alice@example.com", "password123", "user"),
            ("Bob Smith", "bob@example.com", "password123", "user"),
            ("Charlie Brown", "charlie@example.com", "password123", "user"),
            ("Diana Prince", "diana@example.com", "password123", "user"),
            ("Eve Wilson", "eve@example.com", "password123", "user"),
        ]
        for name, email, pwd, role in demo_users:
            u = User(
                name=name,
                email=email,
                password_hash=generate_password_hash(pwd),
                role=role,
                status="active",
            )
            db.session.add(u)
            users.append(u)
        db.session.commit()
        print(f"  Created {len(users)} demo users")

        # ── Create demo files with encryption ──
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        sample_files = [
            "financial_report_2026.pdf",
            "employee_records.xlsx",
            "project_plan.docx",
            "database_backup.sql",
            "config_secrets.yaml",
            "client_contracts.pdf",
            "meeting_notes.txt",
            "architecture_diagram.png",
        ]

        for user in users:
            num_files = random.randint(1, 3)
            for _ in range(num_files):
                fname = random.choice(sample_files)
                raw_key = generate_file_key()
                encrypted_key, iv, tag = encrypt_key_for_storage(raw_key)

                key_record = EncryptionKey(
                    key_value=encrypted_key,
                    iv=iv,
                    tag=tag,
                    key_version=1,
                    algorithm="AES-256-GCM",
                    expiry_date=datetime.now(timezone.utc) + timedelta(days=90),
                    status="active",
                    user_id=user.id,
                )
                db.session.add(key_record)
                db.session.flush()

                stored_name = uuid.uuid4().hex
                storage_path = os.path.join(Config.UPLOAD_FOLDER, stored_name)
                # Create dummy file content and encrypt it
                dummy_content = f"This is simulated content for {fname} owned by {user.name}".encode()
                save_encrypted_file(dummy_content, raw_key, storage_path)

                file_record = File(
                    file_name=stored_name,
                    original_name=fname,
                    file_size=random.randint(1024, 5242880),
                    upload_date=datetime.now(timezone.utc) - timedelta(days=random.randint(0, 30)),
                    encryption_status=True,
                    storage_path=storage_path,
                    owner_id=user.id,
                    key_id=key_record.id,
                )
                db.session.add(file_record)
        db.session.commit()
        print(f"  Created demo files with encryption")

        # ── Generate synthetic activity logs for ML training ──
        actions = ["login", "upload", "download", "key_access", "logout"]
        normal_ips = ["192.168.1.10", "192.168.1.11", "10.0.0.5"]
        suspicious_ips = ["45.33.32.156", "185.220.101.1", "77.247.181.163"]
        devices = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X) Safari/537.36",
            "Mozilla/5.0 (Linux; Android 14) Mobile Chrome/128.0",
        ]

        now = datetime.now(timezone.utc)
        log_entries = []

        # Normal activity patterns (350 entries)
        for _ in range(350):
            user = random.choice(users)
            hours_ago = random.randint(0, 720)  # last 30 days
            ts = now - timedelta(hours=hours_ago)

            log = ActivityLog(
                user_id=user.id,
                action=random.choice(actions),
                timestamp=ts,
                ip_address=random.choice(normal_ips),
                device=random.choice(devices),
                file_access_count=random.randint(0, 5),
                key_usage_count=random.randint(0, 2),
                anomaly_score=None,
                is_anomalous=False,
            )
            log_entries.append(log)

        # Suspicious activity patterns (50 entries – higher counts, unusual IPs)
        for _ in range(50):
            user = random.choice(users)
            hours_ago = random.randint(0, 168)  # last week
            ts = now - timedelta(hours=hours_ago)

            log = ActivityLog(
                user_id=user.id,
                action=random.choice(["download", "key_access", "failed_login"]),
                timestamp=ts,
                ip_address=random.choice(suspicious_ips),
                device="curl/7.88.1",  # unusual agent
                file_access_count=random.randint(20, 100),  # abnormally high
                key_usage_count=random.randint(10, 50),    # abnormally high
                anomaly_score=None,
                is_anomalous=False,
            )
            log_entries.append(log)

        db.session.add_all(log_entries)
        db.session.commit()
        print(f"  Created {len(log_entries)} activity log entries (350 normal + 50 suspicious)")

        # ── Train the Isolation Forest model ──
        print("  Training Isolation Forest model...")
        result = train_model()
        print(f"  Model training result: {result}")

        print("Seeding complete!")


if __name__ == "__main__":
    seed()
