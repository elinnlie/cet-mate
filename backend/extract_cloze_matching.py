"""从 12 套四级真题 PDF 文本层提取 26-45 题，答案取自 ref/cet4_v2.db。

用法: python extract_cloze_matching.py
输出: data/exam/cet4_<year>_<month>_<set>_26_45.json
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

CLOZE_END = "You may not use any of the words in the bank more than once."
MATCH_END = "on Answer Sheet 2."
BLANK = re.compile(r"_{2,}\s*(\d{2})\s*_{2,}")
CLOZE_MARK = re.compile(r"(?m)^[ \t]*A\)")
PARA_MARK = re.compile(r"(?m)^[ \t]*([A-Z])[)][ \t]+")
STMT_MARK = re.compile(r"(?m)^[ \t]*(3[6-9]|4[0-5])[.]?[ \t]*(?=[A-Z])")


def clean(s: str) -> str:
    s = s.replace("\u00a0", " ")
    return re.sub(r"[ \t]+", " ", s).strip()


def join_lines(block: str) -> str:
    return " ".join(clean(x) for x in block.splitlines() if clean(x))


def reflow(block: str) -> str:
    parts = []
    for chunk in re.split(r"\n\s*\n", block):
        line = join_lines(chunk)
        if line:
            parts.append(line)
    return "\n\n".join(parts)


def numbered_markers(text: str) -> str:
    return BLANK.sub(lambda m: "____" + m.group(1) + "____", text)


def load_answers() -> dict[str, dict[int, str]]:
    db = sqlite3.connect(REF_DB)
    rows = db.execute(
        "select g.source_file, q.q_number, q.correct_answer from question q "
        "join question_group g on g.id = q.group_id "
        "where g.group_type in ('cloze', 'matching') and q.q_number between 26 and 45"
    ).fetchall()
    db.close()
    out: dict[str, dict[int, str]] = {}
    for source, no, ans in rows:
        out.setdefault(source, {})[no] = ans.strip().upper()
    return merge(out)


def page_of(pages: list[str], no: int, kind: str) -> int | None:
    pat = (
        re.compile(r"(?:_{2,}\s*%d\s*_{2,}|(?<!\d)%d(?!\d))" % (no, no))
        if kind == "cloze"
        else re.compile(r"(?m)^[ \t]*%d[.]?[ \t]*(?=[A-Z])" % no)
    )
    for i, page in enumerate(pages, 1):
        if pat.search(page):
            return i
    return None


def parse_bank(text: str) -> dict[str, str]:
    bank: dict[str, str] = {}
    for line in text.splitlines():
        line = clean(line)
        if not line:
            continue
        for m in re.finditer(r"([A-O])\)\s*(.*?)(?=\s+[A-O]\)|$)", line):
            label, word = m.group(1), clean(m.group(2))
            if word:
                bank[label] = word
    # PDF 文本层是两栏并排(A)…I) 同一行)，按行读会插成 A,I,B,J…；按标签重排
    return {k: bank[k] for k in sorted(bank)}


def cloze_stems(passage: str) -> dict[int, str]:
    flat = re.sub(r"\s+", " ", passage.replace("\n", " ")).strip()
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z“"“])', flat)
    stems = {}
    for no in range(26, 36):
        pat = re.compile(r"_{2,}\s*%d\s*_{2,}" % no)
        sent = next((s for s in sentences if pat.search(s)), None)
        if sent is None:
            m = pat.search(flat)
            if not m:
                raise ValueError(f"找不到空 {no}")
            sent = flat[max(0, m.start() - 160) : min(len(flat), m.end() + 160)]
        stems[no] = BLANK.sub("____", sent).strip()
    return stems


def parse_matching(body: str) -> tuple[str, dict[str, str], dict[int, str], list[str]]:
    stmts = list(STMT_MARK.finditer(body))
    if [int(m.group(1)) for m in stmts] != list(range(36, 46)):
        raise ValueError(f"陈述题号异常 {[m.group(1) for m in stmts]}")
    first_stmt = stmts[0].start()
    article = body[:first_stmt]
    marks = [m for m in PARA_MARK.finditer(article) if m.start() < first_stmt]
    if not marks:
        raise ValueError("找不到段落标号")

    title = join_lines(article[: marks[0].start()])
    paragraphs: dict[str, str] = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(article)
        paragraphs[m.group(1)] = join_lines(article[m.end() : end])

    content = (title + "\n\n" if title else "") + "\n\n".join(
        f"{k}) {v}" for k, v in paragraphs.items()
    )
    statements: dict[int, str] = {}
    for i, m in enumerate(stmts):
        end = stmts[i + 1].start() if i + 1 < len(stmts) else len(body)
        statements[int(m.group(1))] = join_lines(body[m.end() : end])
    return content, paragraphs, statements, [m.group(1) for m in marks]


def extract(pdf: Path) -> dict:
    reader = PdfReader(str(pdf))
    pages = [(p.extract_text() or "") for p in reader.pages]
    text = "\n".join(pages)

    p3 = text.find("Part III")
    sa = text.find("Section A", p3)
    sb = text.find("Section B", sa)
    sc = text.find("Section C", sb)
    if min(p3, sa, sb, sc) < 0:
        raise ValueError("找不到 Part III / Section A / B / C")

    cloze = text[sa:sb]
    pos = cloze.find(CLOZE_END)
    if pos < 0:
        raise ValueError("找不到选词填空说明末尾")
    body = cloze[pos + len(CLOZE_END) :]
    bank_start = CLOZE_MARK.search(body)
    if not bank_start:
        raise ValueError("找不到词库 A)")
    passage_raw = body[: bank_start.start()]
    if "____" not in passage_raw:
        for no in range(26, 36):
            passage_raw = re.sub(r"(?<!\d)%d(?!\d)" % no, "____%d____" % no, passage_raw)
    bank = parse_bank(body[bank_start.start() :])
    passage = numbered_markers(reflow(passage_raw))
    stems = cloze_stems(passage_raw)
    bank_text = "\n".join(f"{k}. {bank[k]}" for k in sorted(bank))

    match = text[sb:sc]
    mpos = match.find(MATCH_END)
    if mpos < 0:
        raise ValueError("找不到匹配题说明末尾")
    article, paragraphs, statements, labels = parse_matching(match[mpos + len(MATCH_END) :])

    return {
        "passage": passage,
        "bank": bank,
        "bank_text": bank_text,
        "stems": stems,
        "article": article,
        "paragraphs": paragraphs,
        "statements": statements,
        "labels": labels,
        "pages": {
            **{no: page_of(pages, no, "cloze") for no in range(26, 36)},
            **{no: page_of(pages, no, "matching") for no in range(36, 46)},
        },
    }


def validate(name: str, data: dict, answers: dict[int, str]) -> list[str]:
    errs = []
    bank = data["bank"]
    if sorted(bank) != [chr(c) for c in range(65, 80)]:
        errs.append(f"{name}: 词库标签异常 {sorted(bank)}")
    if any(not bank.get(chr(c)) for c in range(65, 80)):
        errs.append(f"{name}: 词库有空词")
    if len(data["passage"]) < 500:
        errs.append(f"{name}: 选词文章过短({len(data['passage'])})")
    if len(data["article"]) < 1000:
        errs.append(f"{name}: 匹配文章过短({len(data['article'])})")

    labels = data["labels"]
    if labels != [chr(65 + i) for i in range(len(labels))]:
        errs.append(f"{name}: 段落标号异常 {labels}")

    for no in range(26, 36):
        stem = data["stems"].get(no, "")
        if "____" not in stem:
            errs.append(f"{name}: {no} 题干缺空格标记")
        ans = answers.get(no)
        if not ans or ans not in bank:
            errs.append(f"{name}: {no} 答案异常 {ans}")
        if data["pages"].get(no) is None:
            errs.append(f"{name}: {no} 缺页码")

    for no in range(36, 46):
        stmt = data["statements"].get(no, "")
        if len(stmt) < 20:
            errs.append(f"{name}: {no} 陈述过短 {stmt!r}")
        ans = answers.get(no)
        if not ans or ans not in labels:
            errs.append(f"{name}: {no} 答案段落异常 {ans}")
        if data["pages"].get(no) is None:
            errs.append(f"{name}: {no} 缺页码")
    return errs


def main() -> None:
    answers_all = load_answers()
    ok = failed = 0
    for pdf in sorted(PAPERS.glob("cet4_*.pdf")):
        m = re.match(r"cet4_(\d{4})_(\d{2})_(\d)\.pdf", pdf.name)
        if not m:
            continue
        year, month, set_no = int(m.group(1)), int(m.group(2)), int(m.group(3))
        ref_key = f"{year}-{month:02d}-CET4-{set_no}.pdf"
        answers = answers_all.get(ref_key, {})
        try:
            data = extract(pdf)
            errs = validate(pdf.name, data, answers)
            if errs:
                for e in errs:
                    print("FAIL", e)
                failed += 1
                continue

            set_cn = "第" + "一二三"[set_no - 1] + "套"
            ans_pdf = f"cet4_{year}_{month:02d}_{set_no}_ans.pdf"
            questions = []
            for no in range(26, 36):
                questions.append(
                    {
                        "no": no,
                        "section": "cloze",
                        "material": "cloze_passage",
                        "stem": data["stems"][no],
                        # 词库已在 word_bank material，题目只留字母作答
                        "options": {},
                        "answer": answers[no],
                        "page": data["pages"][no],
                    }
                )
            for no in range(36, 46):
                questions.append(
                    {
                        "no": no,
                        "section": "matching",
                        "material": "matching_passage",
                        "stem": data["statements"][no],
                        # 段落全文已在 matching_passage material，题目不再重复挂
                        "options": {},
                        "answer": answers[no],
                        "page": data["pages"][no],
                    }
                )
            payload = {
                "paper": {
                    "exam_type": "CET4",
                    "year": year,
                    "month": month,
                    "set_no": set_no,
                    "title": f"{year}年{month}月大学英语四级真题（{set_cn}）",
                    "source_pdf": pdf.name,
                    "answer_pdf": ans_pdf if (DATA / ans_pdf).is_file() else None,
                    "answer_source": f"ref/cet4_v2.db:{ref_key}",
                },
                "sections": [
                    {"code": "cloze", "title": "选词填空", "question_type": "选词填空", "from_no": 26, "to_no": 35},
                    {"code": "matching", "title": "长篇阅读匹配", "question_type": "长篇阅读匹配", "from_no": 36, "to_no": 45},
                ],
                "materials": [
                    {"key": "cloze_passage", "kind": "cloze_passage", "title": "Cloze Passage", "content": data["passage"]},
                    {"key": "word_bank", "kind": "word_bank", "title": "Word Bank", "content": data["bank_text"]},
                    {"key": "matching_passage", "kind": "matching_passage", "title": "Matching Passage", "content": data["article"]},
                ],
                "questions": questions,
            }
            out = DATA / f"cet4_{year}_{month:02d}_{set_no}_26_45.json"
            out.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
            ok += 1
            print(f"OK {pdf.name} -> {out.name} (词{len(data['bank'])}, 段{len(data['labels'])}, 题20)")
        except Exception as exc:
            failed += 1
            print("FAIL", pdf.name, type(exc).__name__, exc)
    print(f"\n完成: 成功 {ok} 套, 失败 {failed} 套")


if __name__ == "__main__":
    main()
