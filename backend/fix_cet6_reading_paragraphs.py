"""给六级仔细阅读文章补段落，对齐四级观感。

用法:
  python fix_cet6_reading_paragraphs.py --dry-run
  python fix_cet6_reading_paragraphs.py

来源:
  - 有文本层的 PDF: 用四级同款 reflow 从 PDF 精确提取 Passage One/Two
  - 扫描版 PDF: 对现有 material.content 规则断段兜底

规则断段: 修复 OCR 连写/断词 -> 切句 -> 按目标长度聚合成段。
"""
import re
import sqlite3
import sys
from pathlib import Path

from pypdf import PdfReader

BASE = Path(__file__).parent
MAIN_DB = BASE / "cet_mate.db"
PAPERS = BASE / "data" / "exam" / "papers"

END = re.compile(r'[.?!]["”’)\]]?$')
SENT = re.compile(r'([.!?]["”’)\]]?)\s*(?=[A-Z“"“])')
TARGET = 450


def reflow_pdf(text: str) -> tuple[str, str] | None:
    """从有文本层的 PDF 提取两篇文章，按 PDF 原始行还原段落。返回 (one, two)。"""
    one = text.find("Passage One")
    two = text.find("Passage Two")
    if one < 0 or two < 0:
        return None
    marks = list(re.finditer(r"(?m)^[ \t]*(4[6-9]|5[0-5])[\.\s]", text))
    nos = sorted({int(m.group(1)) for m in marks})
    if nos != list(range(46, 56)):
        return None
    first46 = next((m for m in marks if m.group(1) == "46"), None)
    mark51 = next((m for m in marks if m.group(1) == "51"), None)
    if not first46 or not mark51:
        return None
    h1 = text.find("based on the following passage.", one)
    h2 = text.find("based on the following passage.", two)
    if h1 < 0 or h2 < 0:
        return None
    p1 = text[h1 + len("based on the following passage."):first46.start()]
    p2 = text[h2 + len("based on the following passage."):mark51.start()]
    return _reflow(p1), _reflow(p2)


def _reflow(content: str) -> str:
    lines = [_clean(ln) for ln in content.split("\n")]
    lines = [ln for ln in lines if ln]
    out = []
    for i, ln in enumerate(lines):
        if i == 0:
            out.append(ln)
        elif END.search(lines[i - 1]) and re.match(r'[“"A-Z]', ln):
            out.append("\n\n" + ln)
        else:
            out.append(" " + ln)
    return "".join(out).strip()


def _clean(line: str) -> str:
    line = line.replace("\u00a0", " ")
    for pat, rep in (
        (r"[ \t]{2,}", " "),
        (r"\s+([,;:.?!])", r"\1"),
        (r"(\w)\s+-\s*(\w)", r"\1-\2"),
    ):
        line = re.sub(pat, rep, line)
    return line.strip()


def to_paras(text: str) -> str:
    """扫描版兜底: 规则切句 + 按长度聚合。"""
    t = re.sub(r"([,;:])(?=[A-Za-z])", r"\1 ", text)
    t = re.sub(r"(\w)-\s+(\w)", r"\1\2", t)
    parts = SENT.split(t)
    sents = []
    i = 0
    while i < len(parts):
        s = parts[i]
        if i + 1 < len(parts) and re.fullmatch(r'[.!?]["”’)\]]?', parts[i + 1]):
            s += parts[i + 1]
            i += 2
        else:
            i += 1
        if s.strip():
            sents.append(s.strip())
    paras = []
    cur = ""
    for s in sents:
        if cur and len(cur) + len(s) + 1 > TARGET:
            paras.append(cur)
            cur = s
        else:
            cur = cur + " " + s if cur else s
    if cur:
        paras.append(cur)
    return "\n\n".join(paras)


def pdf_text(pdf: Path) -> str:
    try:
        reader = PdfReader(str(pdf))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception:
        return ""


def run(dry_run: bool) -> None:
    main = sqlite3.connect(MAIN_DB)
    main.row_factory = sqlite3.Row

    papers = main.execute(
        "select id, source_pdf from exam_papers where exam_type='CET6' order by id"
    ).fetchall()

    stats = {"pdf": 0, "rule": 0, "skip": 0, "skip_no_para": 0}
    for p in papers:
        pid, source = p["id"], p["source_pdf"]
        mats = main.execute(
            "select id, title, content from materials where paper_id=? and kind='passage' order by id",
            (pid,),
        ).fetchall()
        if not mats:
            stats["skip"] += 1
            continue

        pdf = PAPERS / (source or "")
        paired = None
        if pdf.is_file():
            paired = reflow_pdf(pdf_text(pdf))
        if paired:
            stats["pdf"] += 1
            by_title = {"Passage One": paired[0], "Passage Two": paired[1]}
        else:
            stats["rule"] += 1
            by_title = None

        for m in mats:
            if by_title and m["title"] in by_title:
                new = by_title[m["title"]]
            else:
                new = to_paras(m["content"] or "")
            paras = [x for x in new.split("\n\n") if x.strip()]
            if not (2 <= len(paras) <= 20):
                stats["skip_no_para"] += 1
                continue
            if not dry_run:
                main.execute("update materials set content=? where id=?", (new, m["id"]))
    if not dry_run:
        main.commit()
    main.close()
    tag = "预览" if dry_run else "完成"
    print(f"{tag}: PDF精确 {stats['pdf']} 套, 规则断段 {stats['rule']} 套, "
          f"无材料跳过 {stats['skip']} 套, 段落异常跳过 {stats['skip_no_para']} 篇")


if __name__ == "__main__":
    run("--dry-run" in sys.argv)
