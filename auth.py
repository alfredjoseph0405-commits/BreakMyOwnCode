from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
import hashlib
import secrets

hasher = PasswordHasher()


def hash_password(password):
    return hasher.hash(password)


def verify_password(password, stored_hash):
    try:
        return hasher.verify(stored_hash, password)
    except VerifyMismatchError:
        return False




def generate_session_token():
    return secrets.token_urlsafe(32)

def hash_session_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
