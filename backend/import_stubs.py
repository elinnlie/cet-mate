"""为 12 套卷补齐 26-45 占位题（只有题号+答案，做题时看原卷）。

- 已存在的 paper_id 为空的旧占位题挂到 2024.06 第一套
- 其余各套从 ref/cet4_v2.db 取 26-45 答案生成占位题
幂等: 按 (paper_id, question_no) 查找更新。
"""
import re
import sqlite3
from pathlib import Path

from app.db import SessionLocal
from app.models.question import ExamPaper, Question

REF_DB = Path(__file__).parent / "data" / "exam" / "ref" / "cet4_v2.db"


def ref_answers() -> dict[str, dict[int, str]]:
    db = sqlite3.connect(REF_DB)
    out: dict[str, dict[int, str]] = {}
    rows = db.execute(
        "select g.source_file, q.q_number, q.correct_answer from question q "
        "join question_group g on g.id = q.group_id "
        "where g.group_type in ('cloze', 'matching')"
    ).fetchall()
    db.close()
    for source, no, ans in rows:
        out.setdefault(source, {})[no] = ans
    return out


def main() -> None:
    answers = ref_answers()
    db = SessionLocal()
    try:
        papers = db.query(ExamPaper).order_by(ExamPaper.id).all()
        for paper in papers:
            m = re.match(r"cet4_(\d{4})_(\d{2})_(\d)\.pdf", paper.source_pdf or "")
            if not m:
                continue
            ref_key = f"{paper.year}-{paper.month:02d}-CET4-{paper.set_no}.pdf"
            paper_answers = answers.get(ref_key, {})

            if paper.set_no == 1 and paper.year == 2024 and paper.month == 6:
                orphans = db.query(Question).filter(Question.paper_id.is_(None), Question.question_no.between(26, 45)).all()
                for q in orphans:
                    q.paper_id = paper.id
                db.flush()

            created = updated = 0
            for no in range(26, 46):
                ans = paper_answers.get(no)
                if not ans:
                    print(f"{paper.title}: 缺 {no} 答案，跳过")
                    continue
                q = db.query(Question).filter(Question.paper_id == paper.id, Question.question_no == no).first()
                if q is None:
                    q = Question(exam_type=paper.exam_type, question_no=no)
                    db.add(q)
                    created += 1
                else:
                    updated += 1
                q.year = paper.year
                q.section = "Part III Reading Comprehension"
                q.question_type = "选词填空" if no <= 35 else "长篇阅读匹配"
                q.content = ""
                q.answer = ans
                q.paper_id = paper.id
                q.material_id = None
                q.pdf_file = paper.source_pdf
                q.page_no = None
            db.commit()
            total = db.query(Question).filter(Question.paper_id == paper.id).count()
            paper.total_questions = total
            db.commit()
            print(f"{paper.title}: 新建 {created}, 更新 {updated}, 本卷共 {total} 题")
    finally:
        db.close()


if __name__ == "__main__":
    main()
