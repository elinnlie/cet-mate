from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from ..schemas.user import UserCreate, UserResponse, LoginRequest, LevelRequest
from ..services.user import register, authenticate, get_cet_level, set_cet_level
from ..db import get_db
from ..security import create_access_token
from ..deps import get_current_user
from ..models.user import User
from ..config import INVITE_CODES, MAX_USERS, invite_valid
from ..repositories.user import count_all
from .. import ratelimit

router = APIRouter()

LOGIN_PER_IP = (20, 60)
REGISTER_PER_IP = (20, 3600)
FAIL_PER_EMAIL = (5, 300)


def _client_ip(request: Request) -> str:
    # --proxy-headers 已让 uvicorn 用 X-Forwarded-For 覆盖 client
    return request.client.host if request.client else "unknown"


@router.get("/api/auth/register-info")
def register_info_route(db: Session = Depends(get_db)):
    total = count_all(db)
    return {
        "requireInvite": bool(INVITE_CODES),
        "slotsLeft": max(0, MAX_USERS - total) if MAX_USERS > 0 else None,
    }


@router.post("/api/auth/register", response_model=UserResponse)
def register_route(payload: UserCreate, request: Request, db: Session = Depends(get_db)):
    limit, window = REGISTER_PER_IP
    if ratelimit.too_many(f"register:{_client_ip(request)}", limit, window):
        raise HTTPException(status_code=429, detail="注册太频繁，请稍后再试")
    if MAX_USERS > 0 and count_all(db) >= MAX_USERS:
        raise HTTPException(status_code=403, detail="注册名额已满")
    if INVITE_CODES and not invite_valid(payload.invite_code):
        raise HTTPException(status_code=403, detail="邀请码无效")
    return register(db, payload.username, payload.email, payload.password)


@router.post("/api/auth/login")
def login_route(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    limit, window = LOGIN_PER_IP
    if ratelimit.too_many(f"login:{_client_ip(request)}", limit, window):
        raise HTTPException(status_code=429, detail="尝试太频繁，请稍后再试")

    fail_key = f"login-fail:{payload.email}"
    fail_limit, fail_window = FAIL_PER_EMAIL
    if ratelimit.count(fail_key, fail_window) >= fail_limit:
        raise HTTPException(status_code=429, detail="密码错误次数过多，请 5 分钟后再试")

    try:
        user = authenticate(db, payload.email, payload.password)
    except HTTPException:
        ratelimit.record(fail_key)
        raise

    ratelimit.reset(fail_key)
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
