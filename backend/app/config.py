import os

from dotenv import load_dotenv

load_dotenv()

ADMIN_EMAILS = {
    email.strip().lower()
    for email in os.getenv("ADMIN_EMAILS", "").split(",")
    if email.strip()
}


def is_admin(email: str | None) -> bool:
    return bool(email) and email.lower() in ADMIN_EMAILS
