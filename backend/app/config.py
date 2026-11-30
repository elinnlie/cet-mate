import os

from dotenv import load_dotenv

load_dotenv()


def _int_env(name: str, default: int = 0) -> int:
    try:
        return int(os.getenv(name, "") or default)
    except ValueError:
        return default


def _list_env(name: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, "").split(",") if item.strip()]


IS_PROD = os.getenv("APP_ENV", "dev").strip().lower() in {"prod", "production"}

# 本地开发允许缺省，生产环境必须显式配置（见 validate_secret_key）
SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
if not SECRET_KEY and not IS_PROD:
    SECRET_KEY = "dev-insecure-secret-key-local-only"

TOKEN_EXPIRE_MINUTES = _int_env("TOKEN_EXPIRE_MINUTES", 7 * 24 * 60)

CORS_ORIGINS = _list_env("CORS_ORIGINS")

ADMIN_EMAILS = {email.lower() for email in _list_env("ADMIN_EMAILS")}

INVITE_CODES = set(_list_env("INVITE_CODES"))

MAX_USERS = _int_env("MAX_USERS")

WEAK_SECRET_KEYS = {"change-me", "changeme", "secret", "test", "dev-insecure-secret-key-local-only"}


def validate_secret_key() -> None:
    if not IS_PROD:
        return
    if not SECRET_KEY:
        raise RuntimeError(
            "APP_ENV=prod 但未配置 SECRET_KEY。"
            '生成为: python -c "import secrets;print(secrets.token_hex(32))"'
        )
    if SECRET_KEY.lower() in WEAK_SECRET_KEYS or len(SECRET_KEY) < 32:
        raise RuntimeError(
            f"SECRET_KEY 太弱（长度 {len(SECRET_KEY)}，至少 32 位且不能是常见占位值）。"
            '生成为: python -c "import secrets;print(secrets.token_hex(32))"'
        )


def is_admin(email: str | None) -> bool:
    return bool(email) and email.lower() in ADMIN_EMAILS


def invite_valid(code: str | None) -> bool:
    return bool(code) and code.strip() in INVITE_CODES
