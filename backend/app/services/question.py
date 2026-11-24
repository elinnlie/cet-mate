from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..repositories.question import (
    add_study_record,
    get_by_ids,
    list_questions,
    list_wrong_questions,
    remove_wrong_question,
    upsert_wrong_question,
)


def get_questions(db: Session, exam_type: str | None, question_type: str | None) -> dict:
    questions = list_questions(db, exam_type, question_type)
    return {
        "questions": [
            {
                "id": q.id,
                "question_no": q.question_no,
                "exam_type": q.exam_type,
                "year": q.year,
                "question_type": q.question_type,
                "pdf_file": q.pdf_file,
                "page_no": q.page_no,
            }
            for q in questions
        ],
        "total": len(questions),
    }


def submit_answers(db: Session, user_id: int, answers: list[dict]) -> dict:
    ids = [a["question_id"] for a in answers]
    questions = get_by_ids(db, ids)
    if len(questions) != len(set(ids)):
        raise HTTPException(status_code=404, detail="部分题目不存在")

    results = []
    correct_count = 0
    for a in answers:
        q = questions[a["question_id"]]
        user_answer = a["answer"].strip().upper()
        is_correct = user_answer == q.answer.strip().upper()

        add_study_record(db, user_id, q.id, user_answer, is_correct)
        upsert_wrong_question(db, user_id, q.id, is_correct)
        if is_correct:
            correct_count += 1

        results.append(
            {
                "question_id": q.id,
                "question_no": q.question_no,
                "user_answer": user_answer,
                "correct_answer": q.answer,
                "is_correct": is_correct,
            }
        )

    db.commit()
    total = len(answers)
    return {
        "total": total,
        "correct": correct_count,
        "accuracy": round(correct_count / total, 4) if total else 0.0,
        "results": results,
    }


def get_wrong_words(db: Session, user_id: int) -> list[dict]:
    rows = list_wrong_questions(db, user_id)
    return [
        {
            "id": wrong.id,
            "question_id": q.id,
            "question_no": q.question_no,
            "question_type": q.question_type,
            "pdf_file": q.pdf_file,
            "page_no": q.page_no,
            "wrong_count": wrong.wrong_count,
            "status": wrong.status,
        }
        for wrong, q in rows
    ]


def remove_wrong_word(db: Session, user_id: int, question_id: int) -> None:
    if not remove_wrong_question(db, user_id, question_id):
        raise HTTPException(status_code=404, detail="错题不存在")
    db.commit()
