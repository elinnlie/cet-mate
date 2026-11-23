from fastapi import HTTPException
from sqlalchemy.orm import Session
from ..security import hash_password, verify_password
from ..repositories.user import get_by_email, create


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
