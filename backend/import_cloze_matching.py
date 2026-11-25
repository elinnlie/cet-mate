"""导入 26-45 结构化 JSON，按 (paper_id, question_no) 更新现有题，不新建题。

用法:
  python import_cloze_matching.py
  python import_cloze_matching.py <json路径>
"""
import json
import sys
import time
from pathlib import Path

from sqlalchemy.exc import OperationalError

from app.db import SessionLocal
from app.models.question import ExamPaper, Material, Question, QuestionOption

DATA_DIR = Path(__file__).parent / "data" / "exam"
DB_PATH = Path(__file__).parent / "cet_mate.db"


def clear_hot_journal() -> None:
    journal = Path(str(DB_PATH) + "-journal")
    if journal.is_file():
        journal.unlink()


def find_paper(db, meta: dict) -> ExamPaper | None:
    return (
        db.query(ExamPaper)
        .filter(
            ExamPaper.exam_type == meta["exam_type"],
            ExamPaper.year == meta["year"],
            ExamPaper.month == meta["month"],
            ExamPaper.set_no == meta["set_no"],
        )
        .first()
    )


def upsert_material(db, paper_id: int, item: dict) -> Material:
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


def import_paper(db, payload: dict) -> None:
    meta = payload["paper"]
    paper = find_paper(db, meta)
    if paper is None:
        raise ValueError(f"试卷不存在: {meta['title']}")

    materials = {m["key"]: upsert_material(db, paper.id, m) for m in payload["materials"]}
    db.commit()
    sections = {s["code"]: s for s in payload["sections"]}

    updated = 0
    skipped = []
    for item in payload["questions"]:
        question = (
            db.query(Question)
            .filter(Question.paper_id == paper.id, Question.question_no == item["no"])
            .first()
        )
        if question is None:
            skipped.append(item["no"])
            continue

        section = sections[item["section"]]
        question.year = paper.year
        question.section = section["title"]
        question.question_type = section["question_type"]
        question.content = item["stem"]
        question.answer = item["answer"]
        question.paper_id = paper.id
        question.material_id = materials[item["material"]].id
        question.pdf_file = paper.source_pdf
        question.page_no = item.get("page")

        desired = set(item["options"])
        existing = {
            o.option_label: o
            for o in db.query(QuestionOption).filter(QuestionOption.question_id == question.id)
        }
        for label in list(existing):
            if label not in desired:
                db.delete(existing[label])
                del existing[label]
        for label, text in item["options"].items():
            if label in existing:
                existing[label].option_content = text
            else:
                db.add(QuestionOption(question_id=question.id, option_label=label, option_content=text))
        db.commit()
        updated += 1

    skipped_text = f", 跳过 {skipped}" if skipped else ""
    print(f"{paper.title} (id={paper.id}): 材料 {len(materials)}, 更新题 {updated}{skipped_text}")


def main() -> None:
    args = sys.argv[1:]
    paths = [Path(a) for a in args] if args else sorted(DATA_DIR.glob("cet4_*_26_45.json"))
    db = SessionLocal()
    try:
        for path in paths:
            payload = json.loads(path.read_text())
            for attempt in range(20):
                try:
                    import_paper(db, payload)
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
