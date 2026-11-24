from sqlalchemy.orm import Session

from ..models.question import Question, StudyRecord, WrongQuestion


def list_questions(db: Session, exam_type: str | None, question_type: str | None) -> list[Question]:
    q = db.query(Question)
    if exam_type:
        q = q.filter(Question.exam_type == exam_type)
    if question_type:
        q = q.filter(Question.question_type == question_type)
    return q.order_by(Question.question_no).all()


def get_by_ids(db: Session, ids: list[int]) -> dict[int, Question]:
    if not ids:
        return {}
    rows = db.query(Question).filter(Question.id.in_(ids)).all()
    return {q.id: q for q in rows}


def add_study_record(
    db: Session, user_id: int, question_id: int, user_answer: str, is_correct: bool
) -> StudyRecord:
    record = StudyRecord(
        user_id=user_id,
        question_id=question_id,
        user_answer=user_answer,
        is_correct=is_correct,
    )
    db.add(record)
    return record


def get_wrong_question(db: Session, user_id: int, question_id: int) -> WrongQuestion | None:
    return (
        db.query(WrongQuestion)
        .filter(WrongQuestion.user_id == user_id, WrongQuestion.question_id == question_id)
        .first()
    )


def upsert_wrong_question(
    db: Session, user_id: int, question_id: int, is_correct: bool
) -> WrongQuestion | None:
    from datetime import datetime

    existing = get_wrong_question(db, user_id, question_id)
    if is_correct:
        if existing:
            existing.status = "resolved"
            existing.resolved_at = datetime.now()
        return None

    if existing:
        existing.wrong_count += 1
        existing.status = "pending"
        existing.last_wrong_at = datetime.now()
        return existing

    wrong = WrongQuestion(
        user_id=user_id,
        question_id=question_id,
        wrong_count=1,
        status="pending",
        last_wrong_at=datetime.now(),
    )
    db.add(wrong)
    return wrong


def list_wrong_questions(db: Session, user_id: int) -> list[tuple[WrongQuestion, Question]]:
    return (
        db.query(WrongQuestion, Question)
        .join(Question, Question.id == WrongQuestion.question_id)
        .filter(WrongQuestion.user_id == user_id, WrongQuestion.status == "pending")
        .order_by(WrongQuestion.last_wrong_at.desc())
        .all()
    )


def remove_wrong_question(db: Session, user_id: int, question_id: int) -> bool:
    wrong = get_wrong_question(db, user_id, question_id)
    if not wrong:
        return False
    db.delete(wrong)
    return True
