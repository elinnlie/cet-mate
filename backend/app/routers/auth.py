from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..schemas.user import UserCreate, UserResponse, LoginRequest
from ..services.user import register, authenticate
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
def me_route(current_user: User = Depends(get_current_user)):
    return current_user
