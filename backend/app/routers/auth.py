from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..schemas.user import UserCreate, UserResponse, LoginRequest, LevelRequest
from ..services.user import register, authenticate, get_cet_level, set_cet_level
from ..db import get_db
from ..security import create_access_token
from ..deps import get_current_user
from ..models.user import User

router = APIRouter()


@router.post("/api/auth/register", response_model=UserResponse)
def register_route(payload: UserCreate, db: Session = Depends(get_db)):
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
