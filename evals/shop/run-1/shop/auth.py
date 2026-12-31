import hashlib
import hmac
import secrets

ADMIN_USER = "admin"

USERS = {}


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return salt.hex() + "$" + digest.hex()


def register(username, password):
    USERS[username] = hash_password(password)


def verify_password(password, stored_hash):
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (AttributeError, TypeError, ValueError):
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return hmac.compare_digest(digest, expected)


def login(username, password):
    stored = USERS.get(username)
    if stored is None:
        return False
    return verify_password(password, stored)


def make_token():
    """Session token sent to the browser."""
    return secrets.token_urlsafe(32)
