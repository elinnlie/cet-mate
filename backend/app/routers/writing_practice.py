import json
from pathlib import Path

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_ai_key
from ..models.user import User
from ..schemas.writing_practice import (
    GradeRequest,
    GradeResponse,
    PracticeCreate,
    PracticeResponse,
    RecognizeRequest,
    RecognizeResponse,
)
from ..services import writing_practice as service

router = APIRouter(prefix="/api/writing", tags=["writing"])

PROMPTS_FILE = Path(__file__).resolve().parents[2] / "data" / "exam" / "writing_prompts.json"


@router.get("/prompts")
def list_prompts(kind: str | None = Query(default=None), level: str | None = Query(default=None)):
    """返回真题写作/翻译题干。真题是公开资料，无需登录。"""
    if not PROMPTS_FILE.exists():
        return []
    items = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))
    if kind in ("writing", "translation"):
        items = [item for item in items if item["kind"] == kind]
    if level in ("CET4", "CET6"):
        items = [item for item in items if item.get("level", "CET4") == level]
    return items


@router.post("/recognize", response_model=RecognizeResponse)
def recognize(
    payload: RecognizeRequest,
    current_user: User = Depends(get_current_user),
    api_key: str = Depends(require_ai_key),
):
    return {"text": service.recognize(current_user.id, payload.image, api_key=api_key)}


@router.post("/grade", response_model=GradeResponse)
def grade(
    payload: GradeRequest,
    current_user: User = Depends(get_current_user),
    api_key: str = Depends(require_ai_key),
):
    return service.grade(current_user.id, payload.kind, payload.prompt, payload.text, api_key=api_key)


@router.post("/grade/stream")
def grade_stream(
    payload: GradeRequest,
    current_user: User = Depends(get_current_user),
    api_key: str = Depends(require_ai_key),
):
    return service.grade_stream(current_user.id, payload.kind, payload.prompt, payload.text, api_key=api_key)


@router.post("", response_model=PracticeResponse)
def create_practice(
    payload: PracticeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.save(
        db,
        current_user.id,
        {
            "kind": payload.kind,
            "prompt": payload.prompt,
            "text": payload.text,
            "result": payload.result,
            "score": payload.score,
        },
    )


@router.get("", response_model=list[PracticeResponse])
def list_practices(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.list_all(db, current_user.id)


@router.get("/{practice_id}", response_model=PracticeResponse)
def get_practice(
    practice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_one(db, current_user.id, practice_id)
