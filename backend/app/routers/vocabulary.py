from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_ai_key
from ..models.user import User
from ..schemas.vocabulary import (
    WordResponse,
    AddWordRequest,
    UserWordResponse,
    SettingsResponse,
    SettingsRequest,
    SessionResponse,
    ReviewRequest,
    ReviewResponse,
    ArticleResponse,
    WrongWordRequest,
    WrongWordResponse,
    BookResponse,
    BookWordsResponse,
)
from ..services import vocabulary as service

router = APIRouter()


@router.get("/api/vocabulary/books", response_model=list[BookResponse])
def list_books_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.list_books(db)


@router.get("/api/vocabulary/books/{key}/words", response_model=BookWordsResponse)
def list_book_words_route(
    key: str,
    page: int = 1,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.list_book_words(db, key, page)


@router.get("/api/vocabulary/search", response_model=list[WordResponse])
def search_route(
    q: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.search_words(db, q)


@router.post("/api/vocabulary/my", response_model=UserWordResponse)
def add_route(
    payload: AddWordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.add_word(db, current_user.id, payload.word_id)


@router.get("/api/vocabulary/my", response_model=list[UserWordResponse])
def list_my_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.list_my_words(db, current_user.id)


@router.delete("/api/vocabulary/my/{word_id}")
def remove_route(
    word_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service.remove_word(db, current_user.id, word_id)
    return {"message": "已删除"}


@router.get("/api/vocabulary/settings", response_model=SettingsResponse)
def get_settings_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_settings(db, current_user.id)


@router.put("/api/vocabulary/settings", response_model=SettingsResponse)
def update_settings_route(
    payload: SettingsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.update_settings(db, current_user.id, payload.daily_new_word_goal, payload.word_book)


@router.post("/api/vocabulary/sessions/today", response_model=SessionResponse)
def create_today_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_or_create_today_session(db, current_user.id)


@router.get("/api/vocabulary/sessions/today", response_model=SessionResponse)
def get_today_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_today_session(db, current_user.id)


@router.post("/api/vocabulary/reviews", response_model=ReviewResponse)
def review_route(
    payload: ReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.submit_review(db, current_user.id, payload.session_item_id, payload.is_correct)


@router.post("/api/vocabulary/articles/generate", response_model=ArticleResponse)
def generate_article_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    api_key: str = Depends(require_ai_key),
):
    return service.generate_article(db, current_user.id, api_key=api_key)


@router.post("/api/vocabulary/articles/generate/stream")
def generate_article_stream_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    api_key: str = Depends(require_ai_key),
):
    return StreamingResponse(
        service.generate_article_stream(db, current_user.id, api_key=api_key),
        media_type="text/event-stream",
    )


@router.get("/api/vocabulary/articles/{article_id}", response_model=ArticleResponse)
def get_article_route(
    article_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_article(db, current_user.id, article_id)


@router.post("/api/vocabulary/wrong-words", response_model=WrongWordResponse)
def add_wrong_route(
    payload: WrongWordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.add_wrong_word(db, current_user.id, payload.word_id, payload.note)


@router.get("/api/vocabulary/wrong-words", response_model=list[WrongWordResponse])
def list_wrong_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.list_wrong_words(db, current_user.id)


@router.delete("/api/vocabulary/wrong-words/{word_id}")
def remove_wrong_route(
    word_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service.remove_wrong_word(db, current_user.id, word_id)
    return {"message": "已移出易错词本"}
