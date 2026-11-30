from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models.user import User
from ..repositories import feedback as repo

KINDS = ("suggestion", "bug", "other")
STATUSES = ("pending", "processing", "done")


def submit(db: Session, user_id: int, kind: str, content: str, contact: str | None) -> dict:
    if kind not in KINDS:
        raise HTTPException(status_code=400, detail="意见类型无效")
    content = content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="意见内容不能为空")
    if len(content) > 2000:
        raise HTTPException(status_code=400, detail="意见内容不能超过 2000 字")
    item = repo.create(db, user_id, kind, content, (contact or "").strip() or None)
    user = db.query(User).filter(User.id == user_id).first()
    return _dict(item, user.username if user else "")


def list_all(db: Session) -> list[dict]:
    return [_dict(item, username) for item, username in repo.list_all(db)]


def list_public(db: Session) -> list[dict]:
    return [_public_dict(item) for item in repo.list_public(db)]


def set_status(db: Session, feedback_id: int, status: str, resolution: str | None) -> dict:
    if status not in STATUSES:
        raise HTTPException(status_code=400, detail="状态无效")
    item = repo.get(db, feedback_id)
    if item is None:
        raise HTTPException(status_code=404, detail="意见不存在")
    if status == "done" and not (resolution or "").strip():
        raise HTTPException(status_code=400, detail="标记已处理时请填写修复说明")
    item.resolution = (resolution or "").strip() or None
    user = db.query(User).filter(User.id == item.user_id).first()
    return _dict(repo.update_status(db, item, status), user.username if user else "")


def remove(db: Session, feedback_id: int) -> None:
    item = repo.get(db, feedback_id)
    if item is None:
        raise HTTPException(status_code=404, detail="意见不存在")
    repo.delete(db, item)


def _dict(item, username: str) -> dict:
    return {
        "id": item.id,
        "user_id": item.user_id,
        "username": username,
        "kind": item.kind,
        "content": item.content,
        "contact": item.contact,
        "status": item.status,
        "resolution": item.resolution,
        "created_at": item.created_at,
    }


def _public_dict(item) -> dict:
    return {
        "id": item.id,
        "kind": item.kind,
        "content": item.content,
        "status": item.status,
        "resolution": item.resolution,
        "created_at": item.created_at,
    }
