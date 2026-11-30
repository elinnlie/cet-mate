from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import is_admin
from ..db import get_db
from ..deps import get_current_user
from ..models.user import User
from ..schemas.feedback import FeedbackCreate, FeedbackResponse, PublicFeedbackResponse, StatusUpdate
from ..services import feedback as service

router = APIRouter(prefix="/api/feedback", tags=["feedback"])


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not is_admin(current_user.email):
        raise HTTPException(status_code=403, detail="仅管理员可操作")
    return current_user


@router.post("", response_model=FeedbackResponse)
def submit(
    payload: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.submit(db, current_user.id, payload.kind, payload.content, payload.contact)


@router.get("/public", response_model=list[PublicFeedbackResponse])
def list_public(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.list_public(db)


@router.get("/admin", response_model=list[FeedbackResponse])
def list_admin(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return service.list_all(db)


@router.get("/admin/check")
def admin_check(admin: User = Depends(require_admin)):
    return {"isAdmin": True}


@router.patch("/{feedback_id}/status", response_model=FeedbackResponse)
def set_status(
    feedback_id: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return service.set_status(db, feedback_id, payload.status, payload.resolution)


@router.delete("/{feedback_id}", status_code=204)
def remove(
    feedback_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    service.remove(db, feedback_id)
