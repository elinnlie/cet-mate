"""从 12 套四级真题文本层 PDF 提取听力题 1-25，答案取自参考库 ref/cet4_v2.db。

卷面只有选项和问题导语，听力问题本身仅在音频中，故题干存导语。
第三套卷 PDF 不含听力部分，从参考库按题号补题目、选项与答案。
用法: python extract_listening.py
输出: data/exam/cet4_<year>_<month>_<set>_listening.json
"""
import json
import re
import sqlite3
from pathlib import Path

from pypdf import PdfReader

from extra_answers import merge

DATA = Path(__file__).parent / "data" / "exam"
PAPERS = DATA / "papers"
REF_DB = DATA / "ref" / "cet4_v2.db"

INTRO = re.compile(r"^(Questions? \d+ (?:and|to) \d+[^\n]*?)[ \t]*$")
MARK = re.compile(r"(?m)^[ \t]*(1|2|3|4|5|6|7|8|9|1[0-9]|2[0-5])[\.\s]+(?=A\))")


def norm(s: str) -> str:
    s = s.replace("\u00a0", " ").replace("’", "'")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\s*\n\s*", "\n", s)
    return s.strip()


def load_answers() -> dict[str, dict[int, str]]:
    db = sqlite3.connect(REF_DB)
    rows = db.execute(
        "select g.source_file, q.q_number, q.correct_answer from question q "
        "join question_group g on g.id = q.group_id where g.group_type = 'listening'"
    ).fetchall()
    db.close()
    out: dict[str, dict[int, str]] = {}
    for source, no, ans in rows:
        out.setdefault(source, {})[no] = ans
    return merge(out)


def from_ref(ref_key: str) -> dict:
    db = sqlite3.connect(REF_DB)
    groups = {
        gid: title.replace("Listening: ", "")
        for gid, title in db.execute(
            "select id, title from question_group where source_file=? and group_type='listening'",
            (ref_key,),
        )
    }
    questions = []
    for qid, no, ans, gid in db.execute(
        "select q.id, q.q_number, q.correct_answer, q.group_id from question q "
        "join question_group g on g.id=q.group_id where g.source_file=? "
        "and g.group_type='listening' and q.q_number between 1 and 25 order by q.q_number",
        (ref_key,),
    ):
        options = {
            label: norm(text)
            for label, text in db.execute(
                "select label, text from option where question_id=?", (qid,)
            )
        }
        questions.append({
            "no": no,
            "intro": groups.get(gid, ""),
            "options": options,
            "answer": ans,
        })
    db.close()
    return {"questions": questions, "audio": None}


def extract(pdf: Path, answers: dict[int, str], ref_key: str) -> dict:
    reader = PdfReader(str(pdf))
    text = "\n".join((p.extract_text() or "") for p in reader.pages)
    i, j = text.find("Part II"), text.find("Part III")
    if i < 0 or j < 0:
        return from_ref(ref_key)
    seg = text[i:j]

    marks = list(MARK.finditer(seg))
    nos = [int(m.group(1)) for m in marks]
    if not nos:
        return from_ref(ref_key)

    if sorted(set(nos)) != list(range(1, 26)):
        raise ValueError(f"{pdf.name}: 听力题号异常 {sorted(set(nos))}")

    intros = {}
    cur = ""
    for line in seg.split("\n"):
        m = INTRO.match(line.strip())
        if m:
            cur = norm(m.group(1))
    # 每题按其后最近的导语归属：从题号位置往前找最近的导语
    intro_positions = [(m.start(), norm(m.group(1))) for m in re.finditer(r"(?m)^(Questions? \d+ (?:and|to) \d+[^\n]*?)\s*$", seg)]

    blocks = {}
    for idx, m in enumerate(marks):
        end = marks[idx + 1].start() if idx + 1 < len(marks) else len(seg)
        blocks[int(m.group(1))] = seg[m.end():end]

    questions = []
    for no in range(1, 26):
        block = blocks[no]
        for stop in ("Section B", "Section C", "Part III"):
            if stop in block:
                block = block[: block.find(stop)]
        cut = re.search(r"Questions? \d+ (?:and|to) \d+", block)
        if cut:
            block = block[: cut.start()]
        first = re.search(r"A\)", block)
        rest = block[first.start():] if first else ""
        options = {}
        for m in re.finditer(r"([A-D])\)(.*?)(?=[A-D]\)|$)", rest, re.S):
            options[m.group(1)] = norm(m.group(2))
        pos = marks[no - 1].start()
        intro = next((txt for p, txt in reversed(intro_positions) if p < pos), "")
        questions.append({"no": no, "intro": intro, "options": options, "answer": answers.get(no)})

    return {"questions": questions, "audio": None}


def validate(name: str, data: dict, answers: dict[int, str]) -> list[str]:
    errs = []
    qs = data["questions"]
    if not qs:
        return errs
    if [q["no"] for q in qs] != list(range(1, 26)):
        errs.append(f"{name}: 题号不连续")
    for q in qs:
        if set(q["options"]) != {"A", "B", "C", "D"}:
            errs.append(f"{name}: {q['no']} 选项异常 {list(q['options'])}")
        if any(len(v) < 3 for v in q["options"].values()):
            errs.append(f"{name}: {q['no']} 选项过短")
        if not q["intro"]:
            errs.append(f"{name}: {q['no']} 缺导语")
        if q["no"] not in answers or answers[q["no"]] not in "ABCD":
            errs.append(f"{name}: {q['no']} 答案异常 {answers.get(q['no'])}")
    return errs


def main() -> None:
    answers_all = load_answers()
    for pdf in sorted(PAPERS.glob("cet4_*.pdf")):
        m = re.match(r"cet4_(\d{4})_(\d{2})_(\d)\.pdf", pdf.name)
        if not m:
            continue
        year, month, set_no = int(m.group(1)), int(m.group(2)), int(m.group(3))
        ref_key = f"{year}-{month:02d}-CET4-{set_no}.pdf"
        answers = answers_all.get(ref_key, {})
        if not any(n in answers for n in range(1, 26)):
            print(f"SKIP {pdf.name}: 无听力答案")
            continue
        data = extract(pdf, answers, ref_key)
        errs = validate(pdf.name, data, answers)
        if errs:
            print("FAIL", pdf.name)
            for e in errs:
                print("  ", e)
            continue
        out = DATA / f"cet4_{year}_{month:02d}_{set_no}_listening.json"
        out.write_text(json.dumps({
            "paper": {
                "exam_type": "CET4",
                "year": year,
                "month": month,
                "set_no": set_no,
                "answer_source": f"ref/cet4_v2.db:{ref_key}",
            },
            "sections": [{"code": "listening", "title": "听力理解", "question_type": "听力理解", "from_no": 1, "to_no": 25}],
            "questions": data["questions"],
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"OK {pdf.name}: {len(data['questions'])} 题 -> {out.name}")


if __name__ == "__main__":
    main()
