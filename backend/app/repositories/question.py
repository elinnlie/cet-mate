from sqlalchemy.orm import Session

from ..models.question import ExamPaper, Material, Question, QuestionOption, StudyRecord, WrongQuestion


def list_questions(
    db: Session, exam_type: str | None, question_type: str | None, paper_id: int | None = None
) -> list[Question]:
    q = db.query(Question)
    if exam_type:
        q = q.filter(Question.exam_type == exam_type)
    if question_type:
        q = q.filter(Question.question_type == question_type)
    if paper_id:
        q = q.filter(Question.paper_id == paper_id)
    return q.order_by(Question.question_no).all()


def list_papers(db: Session, exam_type: str | None = None) -> list[ExamPaper]:
    q = db.query(ExamPaper)
    if exam_type:
        q = q.filter(ExamPaper.exam_type == exam_type)
    return q.order_by(
        ExamPaper.year.desc(), ExamPaper.month.desc(), ExamPaper.set_no.asc()
    ).all()


def get_paper(db: Session, paper_id: int) -> ExamPaper | None:
    return db.query(ExamPaper).filter(ExamPaper.id == paper_id).first()


def list_materials(db: Session, paper_id: int) -> list[Material]:
    return db.query(Material).filter(Material.paper_id == paper_id).order_by(Material.id).all()


def options_by_question(db: Session, question_ids: list[int]) -> dict[int, list[QuestionOption]]:
    if not question_ids:
        return {}
    rows = (
        db.query(QuestionOption)
        .filter(QuestionOption.question_id.in_(question_ids))
        .order_by(QuestionOption.option_label)
        .all()
    )
    grouped: dict[int, list[QuestionOption]] = {}
    for row in rows:
        grouped.setdefault(row.question_id, []).append(row)
    return grouped


def get_material(db: Session, material_id: int | None) -> Material | None:
    if not material_id:
        return None
    return db.query(Material).filter(Material.id == material_id).first()


def get_question(db: Session, question_id: int) -> Question | None:
    return db.query(Question).filter(Question.id == question_id).first()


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


def latest_study_record(db: Session, user_id: int, question_id: int) -> StudyRecord | None:
    return (
        db.query(StudyRecord)
        .filter(StudyRecord.user_id == user_id, StudyRecord.question_id == question_id)
        .order_by(StudyRecord.id.desc())
        .first()
    )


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
