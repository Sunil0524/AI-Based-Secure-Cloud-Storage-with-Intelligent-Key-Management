"""File management routes – upload, list, download, delete."""

import os
import uuid

from flask import Blueprint, g, jsonify, request, send_file
import io

from config import Config
from models import File, db
from services.activity_monitor import log_activity
from services.anomaly_detector import analyze_single
from services.encryption_service import (
    load_and_decrypt_file,
    save_encrypted_file,
)
from services.key_management_service import create_key, get_raw_key
from services.security_manager import respond_to_threat
from utils.decorators import login_required

files_bp = Blueprint("files", __name__, url_prefix="/api/files")


@files_bp.route("/upload", methods=["POST"])
@login_required
def upload_file():
    """Upload a file – it will be AES-256-GCM encrypted before storage."""
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    uploaded = request.files["file"]
    if uploaded.filename == "":
        return jsonify({"error": "No file selected"}), 400

    file_data = uploaded.read()
    if len(file_data) > Config.MAX_FILE_SIZE:
        return jsonify({"error": "File exceeds maximum size (50 MB)"}), 413

    # Generate a key for this file
    key_record = create_key(g.current_user_id)
    raw_key = get_raw_key(key_record)

    # Create a unique filename and storage path
    stored_name = f"{uuid.uuid4().hex}"
    storage_path = os.path.join(Config.UPLOAD_FOLDER, stored_name)

    # Encrypt and save
    save_encrypted_file(file_data, raw_key, storage_path)

    file_record = File(
        file_name=stored_name,
        original_name=uploaded.filename,
        file_size=len(file_data),
        encryption_status=True,
        storage_path=storage_path,
        owner_id=g.current_user_id,
        key_id=key_record.id,
    )
    db.session.add(file_record)
    db.session.commit()

    # Log activity and run anomaly check
    activity = log_activity(g.current_user_id, "upload")
    score, is_anomalous = analyze_single(activity)
    if is_anomalous:
        respond_to_threat(activity, score)

    return jsonify({
        "message": "File uploaded and encrypted successfully",
        "file": file_record.to_dict(),
    }), 201


@files_bp.route("", methods=["GET"])
@login_required
def list_files():
    """List all files belonging to the current user."""
    files = (
        File.query.filter_by(owner_id=g.current_user_id)
        .order_by(File.upload_date.desc())
        .all()
    )
    return jsonify({"files": [f.to_dict() for f in files]}), 200


@files_bp.route("/<int:file_id>/download", methods=["GET"])
@login_required
def download_file(file_id):
    """Download and decrypt a file."""
    file_record = File.query.get(file_id)
    if not file_record:
        return jsonify({"error": "File not found"}), 404
    if file_record.owner_id != g.current_user_id and g.current_user_role != "admin":
        return jsonify({"error": "Access denied"}), 403

    # Decrypt
    raw_key = get_raw_key(file_record.key)
    try:
        plaintext = load_and_decrypt_file(file_record.storage_path, raw_key)
    except Exception:
        return jsonify({"error": "Decryption failed – key may have been revoked"}), 500

    # Log activity and check for anomalies
    activity = log_activity(g.current_user_id, "download")
    score, is_anomalous = analyze_single(activity)
    if is_anomalous:
        respond_to_threat(activity, score)

    return send_file(
        io.BytesIO(plaintext),
        download_name=file_record.original_name,
        as_attachment=True,
    )


@files_bp.route("/<int:file_id>", methods=["DELETE"])
@login_required
def delete_file(file_id):
    """Delete a file and its encrypted data from storage."""
    file_record = File.query.get(file_id)
    if not file_record:
        return jsonify({"error": "File not found"}), 404
    if file_record.owner_id != g.current_user_id and g.current_user_role != "admin":
        return jsonify({"error": "Access denied"}), 403

    # Remove encrypted file from disk
    if os.path.exists(file_record.storage_path):
        os.remove(file_record.storage_path)

    db.session.delete(file_record)
    db.session.commit()

    log_activity(g.current_user_id, "delete_file")

    return jsonify({"message": "File deleted successfully"}), 200
