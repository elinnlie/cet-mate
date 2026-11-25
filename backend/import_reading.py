"""导入真题结构化 JSON 到数据库。

用法:
  python import_reading.py                    # 导入 data/exam 下全部 12 套
  python import_reading.py <json路径>          # 导入单套
幂等: 试卷按 (exam_type, year, month, set_no) 查找，题目按 (paper_id, question_no) 更新。
"""
import json
import sys
from pathlib import Path

from app.db import SessionLocal
from app.models.question import ExamPaper, Material, Question, QuestionOption

DATA_DIR = Path(__file__).parent / "data" / "exam"


def get_or_create_paper(db, meta: dict) -> ExamPaper:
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
        paper = ExamPaper(
            exam_type=meta["exam_type"],
            year=meta["year"],
            month=meta["month"],
            set_no=meta["set_no"],
        )
        db.add(paper)
    paper.title = meta["title"]
    paper.source_pdf = meta.get("source_pdf")
    paper.answer_pdf = meta.get("answer_pdf")
    db.flush()
    return paper


def get_or_create_material(db, paper_id: int, item: dict) -> Material:
    material = (
        db.query(Material)
        .filter(Material.paper_id == paper_id, Material.title == item["title"])
        .first()
    )
    if material is None:
        material = Material(paper_id=paper_id, title=item["title"])
        db.add(material)
    material.kind = item["kind"]
    material.content = item["content"]
    db.flush()
    return material


def upsert_question(db, paper: ExamPaper, material: Material | None, section: dict, item: dict) -> Question:
    question = (
        db.query(Question)
        .filter(Question.paper_id == paper.id, Question.question_no == item["no"])
        .first()
    )
    if question is None:
        question = Question(exam_type=paper.exam_type, question_no=item["no"])
        db.add(question)
    question.year = paper.year
    question.section = section["title"]
    question.question_type = section["question_type"]
    question.content = item["stem"]
    question.answer = item["answer"]
    question.paper_id = paper.id
    question.material_id = material.id if material else None
    question.pdf_file = paper.source_pdf
    question.page_no = item.get("page")
    db.flush()

    labels = {o.option_label: o for o in db.query(QuestionOption).filter(QuestionOption.question_id == question.id)}
    for label, text in item["options"].items():
        option = labels.get(label)
        if option is None:
            db.add(QuestionOption(question_id=question.id, option_label=label, option_content=text))
        else:
            option.option_content = text
    return question


def import_paper(db, payload: dict) -> None:
    paper = get_or_create_paper(db, payload["paper"])
    materials = {m["key"]: get_or_create_material(db, paper.id, m) for m in payload["materials"]}

    section = payload["sections"][0]
    for item in payload["questions"]:
        upsert_question(db, paper, materials.get(item.get("material")), section, item)

    db.flush()
    paper.total_questions = db.query(Question).filter(Question.paper_id == paper.id).count()
    db.commit()
    print(f"{paper.title} (id={paper.id}): 材料 {len(materials)} 篇, 题目 {len(payload['questions'])} 题")


def main() -> None:
    args = sys.argv[1:]
    paths = [Path(a) for a in args] if args else sorted(DATA_DIR.glob("cet4_*_reading.json"))
    db = SessionLocal()
    try:
        for path in paths:
            import_paper(db, json.loads(path.read_text()))
    finally:
        db.close()


if __name__ == "__main__":
    main()
