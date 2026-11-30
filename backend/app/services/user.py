from fastapi import HTTPException
from sqlalchemy.orm import Session
from ..security import hash_password, verify_password
from ..repositories.user import get_by_email, create
from ..repositories import vocabulary as vocab_repo

DEFAULT_BOOK_BY_LEVEL = {"CET4": "cet4_high", "CET6": "cet6_high"}


def get_cet_level(db: Session, user_id: int) -> str | None:
    return vocab_repo.ensure_profile(db, user_id).cet_level


def set_cet_level(db: Session, user_id: int, level: str) -> dict:
    if level not in DEFAULT_BOOK_BY_LEVEL:
        raise HTTPException(status_code=400, detail="级别只能是 CET4 或 CET6")
    profile = vocab_repo.ensure_profile(db, user_id)
    vocab_repo.update_cet_level(db, profile, level)
    vocab_repo.update_word_book(db, profile, DEFAULT_BOOK_BY_LEVEL[level])
    return {"cet_level": level, "word_book": DEFAULT_BOOK_BY_LEVEL[level]}


def register(db: Session, username: str, email: str, password: str):
    if get_by_email(db, email):
        raise HTTPException(status_code=400, detail="邮箱已被注册")

    hashed = hash_password(password)

    return create(db, username, email, hashed)


def authenticate(db: Session, email: str, password: str):
    user = get_by_email(db, email)
    if not email or not user:
        raise HTTPException(status_code=401, detail="邮箱或密码错误")

    if not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="邮箱或密码错误")

    return user
