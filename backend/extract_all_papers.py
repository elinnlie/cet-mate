"""从 12 套四级真题文本层 PDF 提取仔细阅读(46-55)题目，答案取自参考库 ref/cet4_v2.db。

用法: python extract_all_papers.py
输出: data/exam/cet4_<year>_<month>_<set>_reading.json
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

END = re.compile(r'[.?!]["”’)]?$')

# 参考库缺失的答案，人工从答案册 OCR 文本核对补上。
# (2025-12-CET4-1, 48): 答案册第15页详解"当医生给患者开药时，他们很少考虑服药的最佳时间，因此选项A正确"
MANUAL_ANSWERS = {("2025-12-CET4-1.pdf", 48): "A"}
FIXES = [
    (r"yours elf", "yourself"),
    (r"shrink s", "shrinks"),
    (r"\s+([,;:.?!])", r"\1"),
    (r"(\w)\s+-\s*(\w)", r"\1-\2"),
    (r"[ \t]{2,}", " "),
]


def norm(s: str) -> str:
    s = s.replace("\u00a0", " ")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\s*\n\s*", "\n", s)
    return s.strip()


def clean(line: str) -> str:
    for pat, rep in FIXES:
        line = re.sub(pat, rep, line)
    return line.strip()


def reflow(content: str) -> str:
    lines = [clean(ln) for ln in content.split("\n")]
    lines = [ln for ln in lines if ln]
    out = []
    for i, ln in enumerate(lines):
        if i == 0:
            out.append(ln)
            continue
        prev = lines[i - 1]
        if END.search(prev) and re.match(r'[“"A-Z]', ln):
            out.append("\n\n" + ln)
        else:
            out.append(" " + ln)
    return "".join(out).strip()


def load_answers() -> dict[str, dict[int, str]]:
    db = sqlite3.connect(REF_DB)
    out = {}
    rows = db.execute(
        "select g.source_file, q.q_number, q.correct_answer from question q "
        "join question_group g on g.id = q.group_id where g.group_type = 'reading'"
    ).fetchall()
    for source, no, ans in rows:
        out.setdefault(source, {})[no] = ans
    db.close()
    return merge(out)


def extract(pdf: Path) -> dict:
    reader = PdfReader(str(pdf))
    text = "\n".join((p.extract_text() or "") for p in reader.pages)

    one = text.find("Passage One")
    two = text.find("Passage Two")
    if one < 0 or two < 0:
        raise ValueError(f"{pdf.name}: 找不到 Passage One/Two 锚点")

    marks = list(re.finditer(r"(?m)^[ \t]*(4[6-9]|5[0-5])[\.\s]", text))
    nos = sorted({int(m.group(1)) for m in marks})
    if nos != list(range(46, 56)):
        raise ValueError(f"{pdf.name}: 题号异常 {nos}")

    first_mark = next(m for m in marks if m.group(1) == "46")
    mark51 = next(m for m in marks if m.group(1) == "51")
    header1 = text.find("based on the following passage.", one)
    header2 = text.find("based on the following passage.", two)

    p1 = text[header1 + len("based on the following passage.") : first_mark.start()]
    p2 = text[header2 + len("based on the following passage.") : mark51.start()]

    blocks = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        blocks.setdefault(int(m.group(1)), text[m.end() : end])

    questions = []
    for no in range(46, 56):
        block = blocks[no]
        for stop in ("Passage Two", "Passage One", "Part IV", "Part III"):
            if stop in block:
                block = block[: block.find(stop)]
        first = re.search(r"A\)", block)
        stem = norm(block[: first.start()]) if first else norm(block)
        stem = re.sub(r"\d$", "", stem).strip()
        options = {}
        rest = block[first.start() :] if first else ""
        for m in re.finditer(r"([A-D])\)(.*?)(?=[A-D]\)|$)", rest, re.S):
            options[m.group(1)] = norm(m.group(2))
        questions.append({"no": no, "stem": stem, "options": options})

    page_of = {}
    for no in range(46, 56):
        pattern = re.compile(r"(?m)^[ \t]*%d[\.\s]" % no)
        for i, page in enumerate(reader.pages, 1):
            if pattern.search(page.extract_text() or ""):
                page_of[no] = i
                break

    return {
        "passages": {"passage_one": reflow(p1), "passage_two": reflow(p2)},
        "questions": questions,
        "pages": page_of,
    }


def validate(name: str, data: dict, answers: dict[int, str]) -> list[str]:
    errs = []
    for key in ("passage_one", "passage_two"):
        paras = data["passages"][key].split("\n\n")
        if len(data["passages"][key]) < 1500:
            errs.append(f"{name}: {key} 过短({len(data['passages'][key])}字符)")
        if not (4 <= len(paras) <= 12):
            errs.append(f"{name}: {key} 段落数异常({len(paras)})")
    for q in data["questions"]:
        if set(q["options"].keys()) != {"A", "B", "C", "D"}:
            errs.append(f"{name}: {q['no']} 选项异常 {list(q['options'].keys())}")
        if any(len(v) < 4 for v in q["options"].values()):
            errs.append(f"{name}: {q['no']} 选项过短")
        if not q["stem"]:
            errs.append(f"{name}: {q['no']} 题干为空")
        if q["no"] not in answers:
            errs.append(f"{name}: {q['no']} 参考库缺答案")
        elif answers[q["no"]] not in "ABCD":
            errs.append(f"{name}: {q['no']} 答案异常 {answers[q['no']]}")
    missing_pages = [q["no"] for q in data["questions"] if q["no"] not in data["pages"]]
    if missing_pages:
        errs.append(f"{name}: 缺页码 {missing_pages}")
    return errs


def main() -> None:
    answers_all = load_answers()
    ok, failed = 0, 0
    for pdf in sorted(PAPERS.glob("cet4_*.pdf")):
        m = re.match(r"cet4_(\d{4})_(\d{2})_(\d)\.pdf", pdf.name)
        if not m:
            continue
        year, month, set_no = int(m.group(1)), int(m.group(2)), int(m.group(3))
        ref_key = f"{year}-{month:02d}-CET4-{set_no}.pdf"
        answers = dict(answers_all.get(ref_key, {}))
        for (key, no), ans in MANUAL_ANSWERS.items():
            if key == ref_key:
                answers[no] = ans
        try:
            data = extract(pdf)
            errs = validate(pdf.name, data, answers)
            if errs:
                failed += 1
                for e in errs:
                    print("FAIL", e)
                continue
            for q in data["questions"]:
                if q["no"] not in answers:
                    raise ValueError(f"缺答案 {q['no']}")
        except Exception as exc:
            failed += 1
            print("FAIL", pdf.name, type(exc).__name__, exc)
            continue

        cn_month = f"{month}月"
        set_cn = "第" + "一二三"[set_no - 1] + "套"
        ans_pdf = f"cet4_{year}_{month:02d}_{set_no}_ans.pdf"
        payload = {
            "paper": {
                "exam_type": "CET4",
                "year": year,
                "month": month,
                "set_no": set_no,
                "title": f"{year}年{cn_month}大学英语四级真题（{set_cn}）",
                "source_pdf": pdf.name,
                "answer_pdf": ans_pdf if (DATA / ans_pdf).is_file() else None,
                "answer_source": f"ref/cet4_v2.db:{ref_key}",
            },
            "sections": [
                {"code": "reading", "title": "仔细阅读", "question_type": "仔细阅读", "from_no": 46, "to_no": 55}
            ],
            "materials": [
                {"key": "passage_one", "kind": "passage", "title": "Passage One", "content": data["passages"]["passage_one"]},
                {"key": "passage_two", "kind": "passage", "title": "Passage Two", "content": data["passages"]["passage_two"]},
            ],
            "questions": [
                {
                    "no": q["no"],
                    "material": "passage_one" if q["no"] <= 50 else "passage_two",
                    "stem": q["stem"],
                    "options": q["options"],
                    "answer": answers[q["no"]],
                    "page": data["pages"][q["no"]],
                }
                for q in data["questions"]
            ],
        }
        out = DATA / f"cet4_{year}_{month:02d}_{set_no}_reading.json"
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
        ok += 1
        print(f"OK {pdf.name} -> {out.name} (题10, 段落 {[len(data['passages'][k].split(chr(10)+chr(10))) for k in ('passage_one','passage_two')]})")
    print(f"\n完成: 成功 {ok} 套, 失败 {failed} 套")


if __name__ == "__main__":
    main()
