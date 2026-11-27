"""
AI-Based Secure Cloud Storage with Intelligent Key Management
=============================================================
Main Flask application entry point.

Initializes the database, registers all route blueprints,
serves the frontend SPA, and creates a default admin on first run.
"""

import os

from flask import Flask, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash

from config import Config
from models import User, db


def create_app() -> Flask:
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
    app = Flask(__name__, static_folder=static_dir, static_url_path="/static")
    app.config.from_object(Config)
    app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0  # Disable static file caching

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    db.init_app(app)

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

    # Register API blueprints
    from routes.admin import admin_bp
    from routes.alerts import alerts_bp
    from routes.auth import auth_bp
    from routes.files import files_bp
    from routes.keys import keys_bp
    from routes.monitoring import monitoring_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(files_bp)
    app.register_blueprint(keys_bp)
    app.register_blueprint(monitoring_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(admin_bp)

    # Serve the SPA – any non-API route returns index.html
    @app.route("/")
    @app.route("/<path:path>")
    def serve_spa(path=""):
        if path and os.path.exists(os.path.join(static_dir, path)):
            return send_from_directory(static_dir, path)
        return send_from_directory(static_dir, "index.html")

    with app.app_context():
        db.create_all()
        _seed_admin()

    return app


def _seed_admin():
    """Create a default admin account if one does not exist."""
    if not User.query.filter_by(role="admin").first():
        admin = User(
            name="Admin",
            email="admin@cloudstorage.com",
            password_hash=generate_password_hash("admin123"),
            role="admin",
            status="active",
        )
        db.session.add(admin)
        db.session.commit()
        print("[SEED] Default admin created: admin@cloudstorage.com / admin123")


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
