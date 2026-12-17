"""Fernet field-level encryption for sensitive user data."""

from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

_fernet: Fernet | None = None


def init_encryption(key: str) -> None:
    """Initialize the Fernet cipher with the given key."""
    global _fernet
    try:
        _fernet = Fernet(key.encode() if isinstance(key, str) else key)
    except Exception as exc:
        raise ValueError(f"Invalid ENCRYPTION_KEY: {exc}") from exc


def _get_fernet() -> Fernet:
    """Get the initialized Fernet instance (lazy-init from settings if needed)."""
    global _fernet
    if _fernet is None:
        from app.config import get_settings

        key = get_settings().encryption_key
        if key:
            init_encryption(key)
        else:
            raise RuntimeError("Encryption not initialized and no ENCRYPTION_KEY available.")
    assert _fernet is not None
    return _fernet


def encrypt_field(plaintext: str) -> str:
    """Encrypt a string field. Returns base64-encoded ciphertext."""
    if not plaintext:
        return ""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_field(ciphertext: str) -> str:
    """Decrypt a base64-encoded ciphertext back to plaintext."""
    if not ciphertext:
        return ""
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Failed to decrypt field. Wrong ENCRYPTION_KEY?") from exc


def is_encrypted(value: str) -> bool:
    """Check if a value looks like Fernet ciphertext (starts with gAAAAA)."""
    return bool(value) and value.startswith("gAAAAA")
