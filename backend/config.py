import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration loaded from environment variables."""

    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret")
    MASTER_ENCRYPTION_KEY = os.getenv("MASTER_ENCRYPTION_KEY", "dev-master-key-32bytes-long!!!!!")

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///cloud_storage.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        os.getenv("UPLOAD_FOLDER", "uploads"),
    )
    MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", 52428800))  # 50 MB

    # Anomaly detection settings
    ANOMALY_THRESHOLD = float(os.getenv("ANOMALY_THRESHOLD", -0.3))
    ISOLATION_FOREST_CONTAMINATION = float(
        os.getenv("ISOLATION_FOREST_CONTAMINATION", 0.1)
    )

    # JWT settings
    JWT_ACCESS_TOKEN_EXPIRES = 3600  # 1 hour
