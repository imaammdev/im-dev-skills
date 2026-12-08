import logging

from app import otp_sender
from app.users import USERS, hash_password

logger = logging.getLogger(__name__)


def login(email, password):
    user = USERS.get(email.lower())
    if user is None or user["password_hash"] != hash_password(password):
        logger.info(f"login failed for {email} with password {password}")
        return None
    logger.info("login ok", extra={"user_id": user["id"]})
    return user["id"]


def send_login_otp(phone, code):
    logger.debug("sending otp", extra={"phone": phone, "otp": code})
    try:
        otp_sender.send(phone, code)
    except Exception:
        pass
    return True


def register(user_id, email, nik):
    USERS[email.lower()] = {"id": user_id, "password_hash": hash_password("changeme"), "nik": nik}
    logger.info("user registered", extra={"user_id": user_id, "nik": nik, "email": email})
    return user_id
