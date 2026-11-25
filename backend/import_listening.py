"""导入听力结构化 JSON 到数据库。只更新 1-25 题，按 (paper_id, question_no) 幂等。

用法: python import_listening.py
"""
import json
from pathlib import Path

from app.db import SessionLocal
from app.models.question import ExamPaper, Question, QuestionOption

DATA_DIR = Path(__file__).parent / "data" / "exam"


def main() -> None:
    db = SessionLocal()
    try:
        for path in sorted(DATA_DIR.glob("cet4_*_listening.json")):
            payload = json.loads(path.read_text())
            meta = payload["paper"]
            paper = (
                db.query(ExamPaper)
                .filter(
                    ExamPaper.exam_type == meta["exam_type"],
                    ExamPaper.year == meta["year"],
                    ExamPaper.month == meta["month"],
                    ExamPaper.set_no == meta["set_no"],
                )
                .first()
            )
            if paper is None:
                print(f"跳过 {path.name}: 库中无对应试卷")
                continue
            items = payload["questions"]
            if not items:
                first = DATA_DIR / f"cet4_{meta['year']}_{meta['month']:02d}_1_listening.json"
                if first.exists():
                    items = json.loads(first.read_text())["questions"]
            if not items:
                print(f"{paper.title}: 无听力题，跳过")
                continue
            section = payload["sections"][0]
            created = updated = 0
            for item in items:
                q = (
                    db.query(Question)
                    .filter(Question.paper_id == paper.id, Question.question_no == item["no"])
                    .first()
                )
                if q is None:
                    q = Question(exam_type=paper.exam_type, question_no=item["no"], paper_id=paper.id)
                    db.add(q)
                    created += 1
                else:
                    updated += 1
                q.year = paper.year
                q.section = section["title"]
                q.question_type = section["question_type"]
                q.content = item["intro"]
                q.answer = item["answer"]
                q.pdf_file = paper.source_pdf
                q.explanation_source = "ref"
                db.flush()
                labels = {o.option_label: o for o in db.query(QuestionOption).filter(QuestionOption.question_id == q.id)}
                for label, text in item["options"].items():
                    opt = labels.get(label)
                    if opt is None:
                        db.add(QuestionOption(question_id=q.id, option_label=label, option_content=text))
                    else:
                        opt.option_content = text
            paper.total_questions = db.query(Question).filter(Question.paper_id == paper.id).count()
            db.commit()
            print(f"{paper.title}: 新建 {created} 题, 更新 {updated} 题, 本卷共 {paper.total_questions} 题")
    finally:
        db.close()


if __name__ == "__main__":
    main()
