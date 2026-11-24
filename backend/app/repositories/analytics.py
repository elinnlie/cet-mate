from sqlalchemy import Integer, func
from sqlalchemy.orm import Session

from ..models.question import Question, StudyRecord
from ..models.vocabulary import UserVocabulary, VocabularySession


def count_learned_words(db: Session, user_id: int) -> int:
    return (
        db.query(func.count(UserVocabulary.id))
        .filter(UserVocabulary.user_id == user_id)
        .scalar()
        or 0
    )


def count_mastered_words(db: Session, user_id: int) -> int:
    return (
        db.query(func.count(UserVocabulary.id))
        .filter(UserVocabulary.user_id == user_id, UserVocabulary.mastery_level >= 3)
        .scalar()
        or 0
    )


def count_active_days(db: Session, user_id: int) -> int:
    return (
        db.query(func.count(func.distinct(VocabularySession.study_date)))
        .filter(VocabularySession.user_id == user_id)
        .scalar()
        or 0
    )


def count_answers(db: Session, user_id: int) -> tuple[int, int]:
    total, correct = (
        db.query(
            func.count(StudyRecord.id),
            func.sum(func.cast(StudyRecord.is_correct, Integer)),
        )
        .filter(StudyRecord.user_id == user_id)
        .one()
    )
    return total or 0, int(correct or 0)


def accuracy_by_type(db: Session, user_id: int) -> list[tuple[str | None, int, int]]:
    rows = (
        db.query(
            Question.question_type,
            func.count(StudyRecord.id),
            func.sum(func.cast(StudyRecord.is_correct, Integer)),
        )
        .join(Question, Question.id == StudyRecord.question_id)
        .filter(StudyRecord.user_id == user_id)
        .group_by(Question.question_type)
        .all()
    )
    return [(name, count, int(correct or 0)) for name, count, correct in rows]
