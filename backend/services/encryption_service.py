"""
Encryption Service – AES-256-GCM file encryption and decryption.

Implements the Data Protection Layer from the system architecture:
  File → AES-256 Encryption → Encrypted File → Cloud Storage
"""

import hashlib
import os

from Crypto.Cipher import AES

from config import Config


def _derive_master_key() -> bytes:
    """Derive a 32-byte master key from the configured secret using SHA-256."""
    raw = Config.MASTER_ENCRYPTION_KEY.encode("utf-8")
    return hashlib.sha256(raw).digest()


def generate_file_key() -> bytes:
    """Generate a cryptographically random 32-byte (256-bit) AES key."""
    return os.urandom(32)


def encrypt_key_for_storage(raw_key: bytes) -> tuple[bytes, bytes, bytes]:
    """Encrypt a file key with the master key for safe DB storage.

    Returns (encrypted_key, iv, tag).
    """
    master = _derive_master_key()
    cipher = AES.new(master, AES.MODE_GCM)
    ciphertext, tag = cipher.encrypt_and_digest(raw_key)
    return ciphertext, cipher.nonce, tag


def decrypt_key_from_storage(encrypted_key: bytes, iv: bytes, tag: bytes) -> bytes:
    """Decrypt a file key stored in the database using the master key."""
    master = _derive_master_key()
    cipher = AES.new(master, AES.MODE_GCM, nonce=iv)
    return cipher.decrypt_and_verify(ciphertext=encrypted_key, received_mac_tag=tag)


def encrypt_file(file_data: bytes, key: bytes) -> tuple[bytes, bytes, bytes]:
    """Encrypt file data with AES-256-GCM.

    Returns (ciphertext, nonce, tag).
    """
    cipher = AES.new(key, AES.MODE_GCM)
    ciphertext, tag = cipher.encrypt_and_digest(file_data)
    return ciphertext, cipher.nonce, tag


def decrypt_file(ciphertext: bytes, key: bytes, nonce: bytes, tag: bytes) -> bytes:
    """Decrypt file data using AES-256-GCM."""
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    return cipher.decrypt_and_verify(ciphertext=ciphertext, received_mac_tag=tag)


def save_encrypted_file(file_data: bytes, key: bytes, storage_path: str) -> None:
    """Encrypt file data and write it to disk.

    The on-disk format is: nonce (16 B) || tag (16 B) || ciphertext.
    """
    ciphertext, nonce, tag = encrypt_file(file_data, key)
    os.makedirs(os.path.dirname(storage_path), exist_ok=True)
    with open(storage_path, "wb") as f:
        f.write(nonce)
        f.write(tag)
        f.write(ciphertext)


def load_and_decrypt_file(storage_path: str, key: bytes) -> bytes:
    """Read an encrypted file from disk and return its plaintext bytes."""
    with open(storage_path, "rb") as f:
        nonce = f.read(16)
        tag = f.read(16)
        ciphertext = f.read()
    return decrypt_file(ciphertext, key, nonce, tag)
