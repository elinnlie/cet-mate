from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from jwt import PyJWTError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..repositories.user import get_by_id
from ..security import decode_access_token
from ..schemas.question import (
    QuestionListResponse,
    SubmitRequest,
    SubmitResponse,
    WrongQuestionResponse,
)
from ..services import question as service

router = APIRouter(prefix="/api/questions", tags=["questions"])

EXAM_DIR = Path(__file__).parent.parent.parent / "data" / "exam"
ALLOWED_PDFS = {"cet4_2024_06_1.pdf", "cet4_2024_06_1_ans.pdf"}


@router.get("", response_model=QuestionListResponse)
def list_questions(
    exam_type: str | None = Query(None),
    question_type: str | None = Query(None),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    return service.get_questions(db, exam_type, question_type)


@router.get("/pdf/{filename}")
def get_pdf(filename: str, request: Request, db: Session = Depends(get_db)):
    token = request.query_params.get("token")
    if not token:
        raise HTTPException(status_code=401, detail="未登录")
    try:
        payload = decode_access_token(token)
        user = get_by_id(db, int(payload["sub"]))
    except (PyJWTError, ValueError, KeyError):
        raise HTTPException(status_code=401, detail="登录已失效")
    if user is None:
        raise HTTPException(status_code=401, detail="登录已失效")

    if filename not in ALLOWED_PDFS:
        raise HTTPException(status_code=404, detail="文件不存在")
    path = EXAM_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(path, media_type="application/pdf")


@router.post("/submit", response_model=SubmitResponse)
def submit(
    req: SubmitRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    return service.submit_answers(
        db,
        user.id,
        [{"question_id": a.question_id, "answer": a.answer} for a in req.answers],
    )


@router.get("/wrong", response_model=list[WrongQuestionResponse])
def list_wrong(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return service.get_wrong_words(db, user.id)


@router.delete("/wrong/{question_id}", status_code=204)
def remove_wrong(
    question_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    service.remove_wrong_word(db, user.id, question_id)
