from sqlalchemy.orm import Session

from ..models.feedback import Feedback
from ..models.user import User


def create(db: Session, user_id: int, kind: str, content: str, contact: str | None) -> Feedback:
    item = Feedback(user_id=user_id, kind=kind, content=content, contact=contact, status="pending")
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def list_all(db: Session) -> list[tuple[Feedback, str]]:
    return (
        db.query(Feedback, User.username)
        .join(User, Feedback.user_id == User.id)
        .order_by(Feedback.created_at.desc())
        .all()
    )


def list_public(db: Session) -> list[Feedback]:
    return (
        db.query(Feedback)
        .filter(Feedback.status == "done")
        .order_by(Feedback.created_at.desc())
        .all()
    )


def get(db: Session, feedback_id: int) -> Feedback | None:
    return db.query(Feedback).filter(Feedback.id == feedback_id).first()


def update_status(db: Session, item: Feedback, status: str) -> Feedback:
    item.status = status
    db.commit()
    db.refresh(item)
    return item


def delete(db: Session, item: Feedback) -> None:
    db.delete(item)
    db.commit()
