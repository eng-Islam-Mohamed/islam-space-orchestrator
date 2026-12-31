import hashlib
import hmac
import os
import secrets

ADMIN_USER = "admin"
ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH")

USERS = {}


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return f"pbkdf2_sha256$100000${salt.hex()}${digest.hex()}"


def register(username, password):
    USERS[username] = hash_password(password)


def verify_password(password, stored_hash):
    try:
        algorithm, iterations, salt_hex, digest_hex = stored_hash.split("$")
    except (AttributeError, ValueError):
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    try:
        iterations = int(iterations)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    if iterations <= 0:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return hmac.compare_digest(actual, expected)


def login(username, password):
    if username == ADMIN_USER:
        return ADMIN_PASSWORD_HASH is not None and verify_password(password, ADMIN_PASSWORD_HASH)
    stored = USERS.get(username)
    if stored is None:
        return False
    return verify_password(password, stored)


def make_token():
    """Session token sent to the browser."""
    return secrets.token_urlsafe(32)
