"""导入解析数据，按 (试卷文件, 题号) 匹配题目，幂等更新。

用法:
  python import_explanations.py
"""
import json
import time
from pathlib import Path

from sqlalchemy.exc import OperationalError

from app.db import SessionLocal
from app.models.question import ExamPaper, Question

DATA_PATH = Path(__file__).parent / "data" / "explanations.json"
DB_PATH = Path(__file__).parent / "cet_mate.db"


def clear_hot_journal() -> None:
    journal = Path(str(DB_PATH) + "-journal")
    if journal.is_file():
        journal.unlink()


def import_explanations(db, items: dict) -> int:
    written = 0
    for paper in db.query(ExamPaper).all():
        questions = db.query(Question).filter(Question.paper_id == paper.id).all()
        for q in questions:
            key = (
                f"{paper.year}-{paper.month:02d}-"
                f"{paper.exam_type}-{paper.set_no}.pdf#{q.question_no}"
            )
            item = items.get(key)
            if not item:
                continue
            q.explanation = item["explanation"]
            q.explanation_source = item["source"]
            written += 1
    db.commit()
    return written


def main() -> None:
    payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    db = SessionLocal()
    try:
        for attempt in range(20):
            try:
                written = import_explanations(db, payload["items"])
                print(f"写入 {written} 条解析（数据文件共 {payload['count']} 条）")
                break
            except OperationalError as exc:
                if "disk I/O error" not in str(exc) or attempt == 19:
                    raise
                clear_hot_journal()
                db.rollback()
                time.sleep(0.2)
    finally:
        db.close()


if __name__ == "__main__":
    main()
