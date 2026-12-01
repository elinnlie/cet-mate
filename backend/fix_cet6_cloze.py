"""修复六级选词填空结构化：真实题干 + 词库材料。

用法:
  python fix_cet6_cloze.py --dry-run
  python fix_cet6_cloze.py

- 题干: 把 'Blank N' 替换成 cloze_passage 里含该空的句子（____NN____ 归为 ____）。
- 词库: 从 question_options 的 A-O 选项生成 word_bank 材料（每套卷一份）。
"""
import re
import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).parent
MAIN_DB = BASE / "cet_mate.db"

BLANK = re.compile(r'_{2,}\d{1,2}_{2,}')
# OCR 残留统一归一: __28 / _32_ / _28 / 26_  ->  ____NN____
NO = r'(2[6-9]|3[0-5])'
BLANK_TAIL = re.compile(rf'(?<![\d_])_?{NO}_?(?!\d)')
SENT_END = re.compile(r'[.!?]["”’)\]]?')


def sentence_of(text: str, no: int) -> str:
    """抽出含 ____no____ 的整句；找不到标记返回空串。"""
    text = BLANK_TAIL.sub(lambda m: f'____{m.group(1)}____', text)
    marks = list(BLANK.finditer(text))
    target = next((m for m in marks if str(no) in m.group()), None)
    if not target:
        return ""
    start = 0
    for m in marks:
        if m.end() <= target.start():
            end = SENT_END.search(text, m.end())
            cand = end.end() if end else m.end()
            if cand <= target.start():
                start = cand
    end = SENT_END.search(text, target.end())
    stop = end.end() if end else len(text)
    sent = text[start:stop].strip()
    return BLANK.sub('____', sent)


def word_bank_of(main: sqlite3.Connection, paper_id: int) -> str:
    row = main.execute(
        """select o.option_label, o.option_content
           from question_options o join questions q on o.question_id=q.id
           where q.paper_id=? and q.question_type='选词填空'
             and o.option_label between 'A' and 'O'
           group by o.option_label
           order by o.option_label limit 15""",
        (paper_id,),
    ).fetchall()
    if [r[0] for r in row] != list("ABCDEFGHIJKLMNO"):
        return ""
    return "\n".join(f"{label}. {word}" for label, word in row)


def upsert_word_bank(main: sqlite3.Connection, paper_id: int, content: str) -> int:
    row = main.execute(
        "select id from materials where paper_id=? and title='Word Bank'", (paper_id,)
    ).fetchone()
    if row:
        main.execute(
            "update materials set kind='word_bank', content=? where id=?", (content, row[0])
        )
        return row[0]
    cur = main.execute(
        "insert into materials (paper_id, kind, title, content) values (?, 'word_bank', 'Word Bank', ?)",
        (paper_id, content),
    )
    return cur.lastrowid


def run(dry_run: bool) -> None:
    main = sqlite3.connect(MAIN_DB)
    main.row_factory = sqlite3.Row

    cloze = main.execute(
        """SELECT q.id, q.question_no, q.paper_id, q.content, m.content passage
           FROM questions q LEFT JOIN materials m ON q.material_id=m.id
           WHERE q.exam_type='CET6' AND q.question_type='选词填空'
             AND (q.content IS NULL OR TRIM(q.content)='' OR q.content GLOB 'Blank *')
           ORDER BY q.paper_id, q.question_no"""
    ).fetchall()

    fixed = 0
    fallback = 0
    for q in cloze:
        sent = sentence_of(q["passage"] or "", q["question_no"])
        if not sent:
            sent = f"请结合原文第 {q['question_no']} 空，选出恰当的单词。"
            fallback += 1
        fixed += 1
        if not dry_run:
            main.execute("update questions set content=? where id=?", (sent, q["id"]))

    bank_ok = 0
    bank_miss = 0
    papers = main.execute(
        "select id from exam_papers where exam_type='CET6' order by id"
    ).fetchall()
    for p in papers:
        bank = word_bank_of(main, p["id"])
        if bank:
            bank_ok += 1
            if not dry_run:
                upsert_word_bank(main, p["id"], bank)
        else:
            bank_miss += 1

    if not dry_run:
        main.commit()
    main.close()
    tag = "预览" if dry_run else "完成"
    print(f"{tag}: 题干替换 {fixed} 道(其中引导语兜底 {fallback} 道); "
          f"词库生成 {bank_ok} 套, 缺选项 {bank_miss} 套")


if __name__ == "__main__":
    run("--dry-run" in sys.argv)
