"""Field-level encryption for birth data.

Birth data is the most personal thing this app stores, so profile fields are encrypted
with Fernet (AES-128-CBC + HMAC) before they reach the database rather than relying on
disk encryption alone - a database dump, a backup file or a misconfigured replica then
carries ciphertext, not someone's birth time and location.

The key comes from ENCRYPTION_KEY. In development, a key is derived deterministically
so the app runs out of the box; that derived key is NOT acceptable in production and
`encryption_is_production_ready()` says so, which the launch checklist checks.
"""
from __future__ import annotations

import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken

_DEV_KEY_SEED = "jyotish-dashboard-development-only"


class InsecureEncryptionKey(RuntimeError):
    """Raised when production would otherwise run on the development key."""


def _is_production() -> bool:
    return os.environ.get("ENVIRONMENT", "development").strip().lower() == "production"


def _load_key() -> tuple[bytes, bool]:
    """Returns (key, is_from_environment)."""
    configured = os.environ.get("ENCRYPTION_KEY")
    if configured:
        return configured.encode(), True
    if _is_production():
        # The derived key below is a constant in public source: anyone with the repo can
        # reproduce it and read the data it protects. Encrypting real birth data with it
        # would be worse than not claiming encryption at all, so fail closed.
        raise InsecureEncryptionKey(
            "ENVIRONMENT=production but ENCRYPTION_KEY is not set. Birth data would be "
            "encrypted with the publicly-known development key. Generate one with "
            "`python -m backend.scripts.generate_key` and set ENCRYPTION_KEY."
        )
    derived = base64.urlsafe_b64encode(hashlib.sha256(_DEV_KEY_SEED.encode()).digest())
    return derived, False


def encryption_is_production_ready() -> bool:
    """True when the key came from the environment. Never raises, so the stats endpoint
    and the startup check can report the problem rather than crash on it."""
    return bool(os.environ.get("ENCRYPTION_KEY"))


def _fernet() -> Fernet:
    return Fernet(_load_key()[0])


def encrypt(plaintext: str | None) -> str | None:
    if plaintext is None:
        return None
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str | None) -> str | None:
    if ciphertext is None:
        return None
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken:
        # A key rotation or a restore from a backup taken under a different key: fail
        # closed and say so rather than returning something wrong.
        raise ValueError("Could not decrypt stored birth data with the current ENCRYPTION_KEY")


def generate_key() -> str:
    """For operators setting ENCRYPTION_KEY for the first time."""
    return Fernet.generate_key().decode()
