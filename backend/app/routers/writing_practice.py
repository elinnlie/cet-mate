from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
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


@router.post("/recognize", response_model=RecognizeResponse)
def recognize(
    payload: RecognizeRequest,
    current_user: User = Depends(get_current_user),
):
    return {"text": service.recognize(current_user.id, payload.image)}


@router.post("/grade", response_model=GradeResponse)
def grade(
    payload: GradeRequest,
    current_user: User = Depends(get_current_user),
):
    return service.grade(current_user.id, payload.kind, payload.prompt, payload.text)


@router.post("/grade/stream")
def grade_stream(
    payload: GradeRequest,
    current_user: User = Depends(get_current_user),
):
    return service.grade_stream(current_user.id, payload.kind, payload.prompt, payload.text)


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
