"""从真题 PDF 文本层提取 Part I 写作 / Part IV 翻译题干，输出独立 JSON。
不写数据库，避免与其他导入任务撞库。
"""
import json
import re
from pathlib import Path

from pypdf import PdfReader

BASE = Path(__file__).resolve().parent
PAPERS = BASE / "data" / "exam" / "papers"
OUT = BASE / "data" / "exam" / "writing_prompts.json"

FOOT = re.compile(r"\d{4}\s*年\s*\d+\s*月大学英语(四|六)级考试真题[^\n]*")


def clean(s: str) -> str:
    s = FOOT.sub("", s)
    s = s.replace("\r", "")
    lines = [ln.strip() for ln in s.split("\n")]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines).strip()


def join_cjk_lines(s: str) -> str:
    """中文段落里 PDF 的排版换行会造成断词，把汉字之间的换行合并。"""
    out = []
    for line in s.split("\n"):
        if out and re.match(r"[\u4e00-\u9fff，。；：、“”（）]", line):
            prev = out[-1]
            if re.search(r"[\u4e00-\u9fff，。；：、“”（）]$", prev):
                out[-1] = prev + line
                continue
        out.append(line)
    return "\n".join(out)


def extract(pdf: Path):
    reader = PdfReader(str(pdf))
    text = "\n".join((p.extract_text() or "") for p in reader.pages)
    if len(text) < 1000:
        return None

    writing = None
    m = re.search(r"Part\s+I\s+Writing.*?(?=Part\s+II\b)", text, re.S | re.I)
    if m:
        block = m.group(0)
        d = re.search(r"Directions:\s*(.*)", block, re.S)
        if d:
            writing = clean(d.group(1))
        else:
            # 少数卷（如 2025-06-3）写作题没有 Directions: 前缀，取 Part I 块正文
            lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
            lines = [ln for ln in lines if not re.match(r"^Part\s+I\s+Writing", ln, re.I)]
            writing = clean("\n".join(lines))

    if not writing:
        # 老卷字体编码损坏，Part II 边界变成 "Part Il"/"Part ]I" 导致整块正则失败；
        # 直接按写作 Directions 定位，截到下一个 Part 标题前。
        for dm in re.finditer(r"Directions:\s*For this pa\.?rt.{0,800}", text, re.S | re.I):
            seg = dm.group(0)
            if not re.search(r"write an essay", seg, re.I):
                continue
            cut = re.search(r"\n\s*Part\b", seg)
            writing = clean(seg[:cut.start()] if cut else seg)
            break

    translation = None
    m = re.search(r"Part\s+IV\s+Translation.*?(?=KEYS|\Z)", text, re.S | re.I)
    if m:
        block = m.group(0)
        first = re.search(r"[\u4e00-\u9fff]", block)
        if first:
            translation = join_cjk_lines(clean(block[first.start():]))

    if not writing and not translation:
        return None
    return writing, translation


def main():
    items = []
    for pattern, level in (("cet4_*.pdf", "CET4"), ("cet6_*.pdf", "CET6")):
        for pdf in sorted(PAPERS.glob(pattern)):
            m = re.match(r"cet[46]_(\d{4})_(\d{2})_(\d)\.pdf", pdf.name)
            if not m:
                continue
            year, month, set_no = int(m.group(1)), int(m.group(2)), int(m.group(3))
            result = extract(pdf)
            if not result:
                print("SKIP", pdf.name, "(无文本层或未找到题干)")
                continue
            writing, translation = result
            lv = "六级" if level == "CET6" else None
            for kind, prompt in (("writing", writing), ("translation", translation)):
                if not prompt:
                    continue
                items.append({
                    "id": f"{level.lower()}-{year}-{month:02d}-{set_no}-{kind}" if lv else f"{year}-{month:02d}-{set_no}-{kind}",
                    "level": level,
                    "year": year,
                    "month": month,
                    "set_no": set_no,
                    "kind": kind,
                    "label": f"{year}年{month}月 第{set_no}套（{lv}）" if lv else f"{year}年{month}月 第{set_no}套",
                    "prompt": prompt,
                })
                print("OK", pdf.name, kind, len(prompt))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT, len(items), "条")


if __name__ == "__main__":
    main()
