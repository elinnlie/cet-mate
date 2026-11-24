import re
import sys
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).parent))
from app.db import SessionLocal
from app.models.question import Question

DATA_DIR = Path(__file__).parent / "data" / "exam"

EXAM_TYPE = "CET4"
YEAR = 2024
PDF_FILE = "cet4_2024_06_1.pdf"
ANSWER_FILE = "ans_quick.pdf"

SECTION_BY_NO = {}
for n in range(26, 36):
    SECTION_BY_NO[n] = "选词填空"
for n in range(36, 46):
    SECTION_BY_NO[n] = "长篇阅读匹配"
for n in range(46, 56):
    SECTION_BY_NO[n] = "仔细阅读"


def read_pdf(path: Path) -> str:
    return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)


def parse_answers(text: str) -> dict[int, str]:
    answers = {}
    lines = text.splitlines()
    for i, line in enumerate(lines[:-1]):
        nums = re.findall(r"\b(\d{1,2})\b", line)
        if len(nums) < 4:
            continue
        letters = re.findall(r"\b([A-O])\b", lines[i + 1])
        if len(letters) < len(nums):
            continue
        for n, letter in zip(nums, letters):
            answers[int(n)] = letter
    return answers


def find_page(pdf_path: Path, question_no: int) -> int | None:
    pattern = re.compile(rf"\b{question_no}\s*\.")
    for idx, page in enumerate(PdfReader(str(pdf_path)).pages, start=1):
        if pattern.search(page.extract_text() or ""):
            return idx
    return None


def main():
    answers = parse_answers(read_pdf(DATA_DIR / ANSWER_FILE))
    missing = [n for n in SECTION_BY_NO if n not in answers]
    if missing:
        print("答案缺失，终止导入:", missing)
        return

    db = SessionLocal()
    added = 0
    skipped = 0
    for no, section in SECTION_BY_NO.items():
        exists = (
            db.query(Question)
            .filter(
                Question.exam_type == EXAM_TYPE,
                Question.year == YEAR,
                Question.question_no == no,
            )
            .first()
        )
        if exists:
            skipped += 1
            continue

        page = find_page(DATA_DIR / PDF_FILE, no)
        db.add(
            Question(
                exam_type=EXAM_TYPE,
                year=YEAR,
                section="Part III Reading Comprehension",
                question_type=section,
                content=f"{YEAR}年6月四级第{no}题（{section}）",
                answer=answers[no],
                question_no=no,
                pdf_file=PDF_FILE,
                page_no=page,
            )
        )
        added += 1
    db.commit()
    db.close()
    print(f"导入完成: 新增 {added} 题, 跳过 {skipped} 题（共 {len(SECTION_BY_NO)} 题）")


if __name__ == "__main__":
    main()
