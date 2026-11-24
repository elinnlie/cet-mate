from sqlalchemy.orm import Session

from ..repositories import analytics as repo


def get_overview(db: Session, user_id: int) -> dict:
    total, correct = repo.count_answers(db, user_id)
    rows = repo.accuracy_by_type(db, user_id)

    type_accuracy = [
        {
            "question_type": name or "未分类",
            "total": count,
            "correct": right,
            "accuracy": round(right / count, 4) if count else 0.0,
        }
        for name, count, right in sorted(
            rows, key=lambda row: row[2] / row[1] if row[1] else 0
        )
    ]

    return {
        "learned_words": repo.count_learned_words(db, user_id),
        "mastered_words": repo.count_mastered_words(db, user_id),
        "active_days": repo.count_active_days(db, user_id),
        "total_answers": total,
        "accuracy": round(correct / total, 4) if total else 0.0,
        "type_accuracy": type_accuracy,
        "study_time": None,
        "level_prediction": None,
    }
