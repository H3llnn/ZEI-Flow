"""Local dashboard credentials; no Discord or network dependencies."""
import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path

ITERATIONS = 600_000


def hash_password(password):
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()
    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest}"


def verify_password(password, encoded):
    if not isinstance(password, str) or not isinstance(encoded, str):
        return False
    try:
        algorithm, iterations, salt, expected = encoded.split("$")
        if algorithm != "pbkdf2_sha256" or int(iterations) != ITERATIONS:
            return False
        if len(salt) != 32 or len(expected) != 64:
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()
        return hmac.compare_digest(digest, expected)
    except (ValueError, TypeError):
        return False


def load_auth(path):
    try:
        cfg = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(cfg, dict) or not isinstance(cfg.get("username"), str) or not cfg["username"].strip():
            return None
        encoded = cfg.get("password_hash", "")
        parts = encoded.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256" or parts[1] != str(ITERATIONS):
            return None
        if len(bytes.fromhex(parts[2])) != 16 or len(bytes.fromhex(parts[3])) != 32:
            return None
        secret = cfg.get("secret_key", "")
        if not isinstance(secret, str) or len(bytes.fromhex(secret)) != 32:
            return None
        return cfg
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def save_auth(path, username, password):
    if not username.strip():
        raise ValueError("Username is required")
    cfg = {"username": username.strip(), "password_hash": hash_password(password), "secret_key": secrets.token_hex(32)}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.tmp")
    try:
        temporary.write_text(json.dumps(cfg, indent=4), encoding="utf-8")
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()
    return cfg
