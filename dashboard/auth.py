"""Local dashboard credentials; no Discord or network dependencies."""
import hashlib
import hmac
import json
import os
import secrets
import tempfile
import threading
from pathlib import Path

ITERATIONS = 600_000
AUTH_LOCK = threading.RLock()


def auth_version(cfg):
    """Stable for legacy auth files; reads never migrate credentials."""
    return cfg.get('session_version') or hashlib.sha256((cfg['secret_key'] + cfg['password_hash']).encode()).hexdigest()


def change_dashboard_auth(path, password, expected_version, new_password=None):
    with AUTH_LOCK:
        cfg = load_auth(path)
        if not cfg or not hmac.compare_digest(auth_version(cfg), expected_version):
            raise ValueError('Sesi berubah. Login kembali sebelum melanjutkan.')
        if not verify_password(password, cfg['password_hash']):
            raise ValueError('Password saat ini tidak cocok.')
        updated = dict(cfg)
        if new_password is not None:
            updated['password_hash'] = hash_password(new_password)
        updated['session_version'] = secrets.token_hex(32)
        path = Path(path)
        backup_dir = path.parent.parent / 'backups' / 'auth'
        backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.NamedTemporaryFile(prefix='auth-', suffix='.bak', dir=backup_dir, delete=False) as backup:
            backup.write(path.read_bytes())
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', prefix='.auth-', suffix='.tmp', dir=path.parent, delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(updated, stream, indent=4)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            if temporary and temporary.exists():
                temporary.unlink()
        return updated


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
        if 'session_version' in cfg:
            value = cfg['session_version']
            if not isinstance(value, str) or len(bytes.fromhex(value)) != 32:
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
