from sqlalchemy.orm import Session

from ..models.writing_practice import WritingPractice


def list_practices(db: Session, user_id: int) -> list[WritingPractice]:
    return (
        db.query(WritingPractice)
        .filter(WritingPractice.user_id == user_id)
        .order_by(WritingPractice.created_at.desc(), WritingPractice.id.desc())
        .all()
    )


def get_practice(db: Session, user_id: int, practice_id: int) -> WritingPractice | None:
    return (
        db.query(WritingPractice)
        .filter(WritingPractice.user_id == user_id, WritingPractice.id == practice_id)
        .first()
    )


def add_practice(
    db: Session,
    user_id: int,
    kind: str,
    prompt: str,
    text: str,
    result_json: str,
    score: int | None,
) -> WritingPractice:
    practice = WritingPractice(
        user_id=user_id,
        kind=kind,
        prompt=prompt,
        recognized_text=text,
        result_json=result_json,
        score=score,
    )
    db.add(practice)
    return practice
