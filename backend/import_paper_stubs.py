"""为全部试卷建立 paper 与占位题（题号+答案），不覆盖已有结构化题目。"""
import json
import re
import sqlite3
from pathlib import Path

from app.db import SessionLocal
from app.models.question import ExamPaper, Question

DATA = Path(__file__).parent / "data" / "exam"
REF_DB = DATA / "ref" / "cet4_v2.db"
EXTRA = DATA / "ref" / "extra_answers.json"


def load_answers() -> dict[str, dict[int, str]]:
    db = sqlite3.connect(REF_DB)
    rows = db.execute(
        "select g.source_file, q.q_number, q.correct_answer from question q "
        "join question_group g on g.id = q.group_id"
    ).fetchall()
    db.close()
    out: dict[str, dict[int, str]] = {}
    for source, no, ans in rows:
        out.setdefault(source, {})[no] = str(ans).strip().upper()
    extra = json.loads(EXTRA.read_text(encoding="utf-8"))
    for key, vals in extra["answers"].items():
        for no, ans in vals.items():
            out.setdefault(key, {})[int(no)] = str(ans).strip().upper()
    for alias, real in extra["aliases"].items():
        if real in out:
            out[alias] = out[real]
    return out


def section_of(no: int) -> tuple[str, str]:
    if no <= 25:
        return "Part II Listening Comprehension", "听力理解"
    if no <= 35:
        return "Part III Reading Comprehension", "选词填空"
    if no <= 45:
        return "Part III Reading Comprehension", "长篇阅读匹配"
    return "Part III Reading Comprehension", "仔细阅读"


def main() -> None:
    answers = load_answers()
    for pdf in sorted((DATA / "papers").glob("cet4_*.pdf")):
        m = re.match(r"cet4_(\d{4})_(\d{2})_(\d)\.pdf", pdf.name)
        if not m:
            continue
        year, month, set_no = int(m.group(1)), int(m.group(2)), int(m.group(3))
        key = f"{year}-{month:02d}-CET4-{set_no}.pdf"
        paper_answers = answers.get(key, {})
        if not paper_answers:
            print(f"SKIP {pdf.name}: 无答案")
            continue
        db = SessionLocal()
        try:
            paper = (
                db.query(ExamPaper)
                .filter(ExamPaper.exam_type == "CET4", ExamPaper.year == year,
                        ExamPaper.month == month, ExamPaper.set_no == set_no)
                .first()
            )
            set_cn = "第" + "一二三"[set_no - 1] + "套"
            title = f"{year}年{month}月大学英语四级真题（{set_cn}）"
            if paper is None:
                paper = ExamPaper(exam_type="CET4", year=year, month=month,
                                  set_no=set_no, title=title, source_pdf=pdf.name)
                db.add(paper)
                db.flush()
            paper.title = title
            paper.source_pdf = pdf.name
            ans_pdf = DATA / f"cet4_{year}_{month:02d}_{set_no}_ans.pdf"
            if ans_pdf.is_file():
                paper.answer_pdf = ans_pdf.name
            created = 0
            for no, ans in sorted(paper_answers.items()):
                q = (
                    db.query(Question)
                    .filter(Question.paper_id == paper.id, Question.question_no == no)
                    .first()
                )
                if q is not None:
                    continue
                section, qtype = section_of(no)
                q = Question(exam_type="CET4", question_no=no, paper_id=paper.id)
                q.year = year
                q.section = section
                q.question_type = qtype
                q.content = ""
                q.answer = ans
                q.pdf_file = pdf.name
                db.add(q)
                created += 1
            db.flush()
            paper.total_questions = (
                db.query(Question).filter(Question.paper_id == paper.id).count()
            )
            db.commit()
            print(f"OK {pdf.name}: 新建 {created}, 本卷共 {paper.total_questions} 题", flush=True)
        except Exception as exc:
            db.rollback()
            print("FAIL", pdf.name, type(exc).__name__, exc, flush=True)
        finally:
            db.close()


if __name__ == "__main__":
    main()
