from pathlib import Path
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, StreamingResponse
from jwt import PyJWTError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_ai_key
from ..repositories.user import get_by_id
from ..security import decode_access_token
from ..schemas.question import (
    ExplanationResponse,
    PaperResponse,
    QuestionContextResponse,
    QuestionListResponse,
    SubmitRequest,
    SubmitResponse,
    TranslationResponse,
    WrongQuestionResponse,
)
from ..services import question as service

router = APIRouter(prefix="/api/questions", tags=["questions"])
paper_router = APIRouter(prefix="/api/papers", tags=["papers"])
material_router = APIRouter(prefix="/api/materials", tags=["materials"])

EXAM_DIR = Path(__file__).parent.parent.parent / "data" / "exam"
PDF_NAME_RE = re.compile(r"^cet[46]_\d{4}_\d{2}_\d(_ans)?\.pdf$")


@paper_router.get("", response_model=list[PaperResponse])
def list_papers(
    exam_type: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    return service.get_paper_list(db, exam_type)


@paper_router.get("/{paper_id}", response_model=PaperResponse)
def get_paper(paper_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return service.get_paper_detail(db, paper_id)


@router.get("", response_model=QuestionListResponse)
def list_questions(
    exam_type: str | None = Query(None),
    question_type: str | None = Query(None),
    paper_id: int | None = Query(None),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    return service.get_questions(db, exam_type, question_type, paper_id)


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

    if not PDF_NAME_RE.match(filename):
        raise HTTPException(status_code=404, detail="文件不存在")
    path = EXAM_DIR / filename
    if not path.is_file():
        path = EXAM_DIR / "papers" / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(path, media_type="application/pdf")


@material_router.post("/{material_id}/translation", response_model=TranslationResponse)
def translate_material(
    material_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
    api_key: str = Depends(require_ai_key),
):
    return service.generate_translation(db, material_id, api_key=api_key)


@material_router.post("/{material_id}/translation/stream")
def translate_material_stream(
    material_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
    api_key: str = Depends(require_ai_key),
):
    return StreamingResponse(
        service.generate_translation_stream(db, material_id, api_key=api_key),
        media_type="text/event-stream",
    )


@router.get("/{question_id}/context", response_model=QuestionContextResponse)
def question_context(
    question_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    return service.get_question_context(db, user.id, question_id)


@router.post("/{question_id}/explanation", response_model=ExplanationResponse)
def explain(
    question_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
    api_key: str = Depends(require_ai_key),
):
    return service.generate_explanation(db, question_id, api_key=api_key)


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
