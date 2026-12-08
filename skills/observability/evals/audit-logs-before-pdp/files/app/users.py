import hashlib

USERS = {}


def hash_password(password):
    return hashlib.sha256(("demo-salt:" + password).encode()).hexdigest()
