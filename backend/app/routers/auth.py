from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..schemas.user import UserCreate, UserResponse, LoginRequest, LevelRequest
from ..services.user import register, authenticate, get_cet_level, set_cet_level
from ..db import get_db
from ..security import create_access_token
from ..deps import get_current_user
from ..models.user import User
from ..config import INVITE_CODES, MAX_USERS, invite_valid
from ..repositories.user import count_all

router = APIRouter()


@router.get("/api/auth/register-info")
def register_info_route(db: Session = Depends(get_db)):
    total = count_all(db)
    return {
        "requireInvite": bool(INVITE_CODES),
        "slotsLeft": max(0, MAX_USERS - total) if MAX_USERS > 0 else None,
    }


@router.post("/api/auth/register", response_model=UserResponse)
def register_route(payload: UserCreate, db: Session = Depends(get_db)):
    if MAX_USERS > 0 and count_all(db) >= MAX_USERS:
        raise HTTPException(status_code=403, detail="注册名额已满")
    if INVITE_CODES and not invite_valid(payload.invite_code):
        raise HTTPException(status_code=403, detail="邀请码无效")
    return register(db, payload.username, payload.email, payload.password)


@router.post("/api/auth/login")
def login_route(payload: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate(db, payload.email, payload.password)
    access_token = create_access_token(user.id)
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/api/auth/me", response_model=UserResponse)
def me_route(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "cet_level": get_cet_level(db, current_user.id),
    }


@router.put("/api/auth/level")
def set_level_route(
    payload: LevelRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return set_cet_level(db, current_user.id, payload.cet_level)
