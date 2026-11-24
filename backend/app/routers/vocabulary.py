from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models.user import User
from ..schemas.vocabulary import WordResponse, AddWordRequest, UserWordResponse
from ..services.vocabulary import (
    search_words,
    add_word,
    list_my_words,
    remove_word,
)

router = APIRouter()


@router.get("/api/vocabulary/search", response_model=list[WordResponse])
def search_route(
    q: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return search_words(db, q)


@router.post("/api/vocabulary/my", response_model=UserWordResponse)
def add_route(
    payload: AddWordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return add_word(db, current_user.id, payload.word_id)


@router.get("/api/vocabulary/my", response_model=list[UserWordResponse])
def list_my_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_my_words(db, current_user.id)


@router.delete("/api/vocabulary/my/{word_id}")
def remove_route(
    word_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    remove_word(db, current_user.id, word_id)
    return {"message": "已删除"}
