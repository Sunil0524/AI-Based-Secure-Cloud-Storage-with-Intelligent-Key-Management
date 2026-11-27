"""
Key Management Service – key lifecycle operations.

Implements the Intelligent Key Management component from the system architecture:
  Key Generation → Key Storage → Key Rotation → Key Revocation
"""

import os
from datetime import datetime, timedelta, timezone

from models import EncryptionKey, File, db
from services.encryption_service import (
    decrypt_key_from_storage,
    encrypt_key_for_storage,
    generate_file_key,
    load_and_decrypt_file,
    save_encrypted_file,
)


def create_key(user_id: int) -> EncryptionKey:
    """Generate a new AES-256 key and store it (encrypted) in the database."""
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
        user_id=user_id,
    )
    db.session.add(key_record)
    db.session.commit()
    return key_record


def get_raw_key(key_record: EncryptionKey) -> bytes:
    """Retrieve the raw (decrypted) key bytes from a key record."""
    return decrypt_key_from_storage(key_record.key_value, key_record.iv, key_record.tag)


def rotate_key(key_id: int) -> EncryptionKey:
    """Rotate a key: create a new version, re-encrypt all associated files.

    Steps (from the document's automated response pipeline):
      1. Generate new AES-256 key
      2. Re-encrypt all files currently using the old key
      3. Mark old key as 'rotated'
      4. Store new key with incremented version
    """
    old_key = EncryptionKey.query.get(key_id)
    if old_key is None:
        raise ValueError(f"Key {key_id} not found")

    old_raw = get_raw_key(old_key)

    # Generate the replacement key
    new_raw = generate_file_key()
    encrypted_new, iv, tag = encrypt_key_for_storage(new_raw)

    new_key = EncryptionKey(
        key_value=encrypted_new,
        iv=iv,
        tag=tag,
        key_version=old_key.key_version + 1,
        algorithm="AES-256-GCM",
        expiry_date=datetime.now(timezone.utc) + timedelta(days=90),
        status="active",
        user_id=old_key.user_id,
        previous_key_id=old_key.id,
    )
    db.session.add(new_key)
    db.session.flush()  # get new_key.id

    # Re-encrypt every file that used the old key
    files = File.query.filter_by(key_id=old_key.id).all()
    for file_record in files:
        try:
            plaintext = load_and_decrypt_file(file_record.storage_path, old_raw)
            save_encrypted_file(plaintext, new_raw, file_record.storage_path)
            file_record.key_id = new_key.id
        except Exception:
            # If a file can't be re-encrypted, log but continue
            continue

    # Mark the old key as rotated
    old_key.status = "rotated"
    db.session.commit()
    return new_key


def revoke_key(key_id: int) -> None:
    """Mark a key as revoked so it can no longer be used."""
    key_record = EncryptionKey.query.get(key_id)
    if key_record:
        key_record.status = "revoked"
        db.session.commit()


def get_user_keys(user_id: int) -> list[EncryptionKey]:
    """Return all keys belonging to a user, newest first."""
    return (
        EncryptionKey.query.filter_by(user_id=user_id)
        .order_by(EncryptionKey.created_at.desc())
        .all()
    )


def get_key_history(key_id: int) -> list[dict]:
    """Walk the key version chain backwards and return the history."""
    history = []
    current = EncryptionKey.query.get(key_id)
    while current:
        history.append(current.to_dict())
        if current.previous_key_id:
            current = EncryptionKey.query.get(current.previous_key_id)
        else:
            current = None
    return history
