import os

from dotenv import load_dotenv

load_dotenv()


def _int_env(name: str, default: int = 0) -> int:
    try:
        return int(os.getenv(name, "") or default)
    except ValueError:
        return default


ADMIN_EMAILS = {
    email.strip().lower()
    for email in os.getenv("ADMIN_EMAILS", "").split(",")
    if email.strip()
}

INVITE_CODES = {
    code.strip()
    for code in os.getenv("INVITE_CODES", "").split(",")
    if code.strip()
}

MAX_USERS = _int_env("MAX_USERS")


def is_admin(email: str | None) -> bool:
    return bool(email) and email.lower() in ADMIN_EMAILS


def invite_valid(code: str | None) -> bool:
    return bool(code) and code.strip() in INVITE_CODES
