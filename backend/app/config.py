ADMIN_EMAILS = {
    "demo@cet.com",
    "admin@example.com",
}


def is_admin(email: str | None) -> bool:
    return bool(email) and email.lower() in ADMIN_EMAILS
