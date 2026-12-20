"""Prints a fresh ENCRYPTION_KEY. Set it once, keep it safe, and never rotate it
without re-encrypting: stored birth data cannot be read back under a different key.

    python -m backend.scripts.generate_key
"""
from backend.accounts.crypto import generate_key

if __name__ == "__main__":
    print(generate_key())
