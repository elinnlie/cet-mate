"""从参考库导入六级材料（阅读文章/选词词库/匹配段落）并回填 material_id。

用法:
  python import_cet6_materials.py --dry-run   # 只统计，不写库
  python import_cet6_materials.py             # 正式执行

规则:
  - 读 ref 库 question_group（source_file 含 CET6，group_type 取 reading/cloze/matching）
  - 文件名按 import_cet6.py 同款正则解析，合卷(-2-3)拆成多套，材料各插一份
  - cloze 组: passage 清洗为 cloze_passage（裸题号转 ____NN____），word_bank 取组内第一题的 A-O 选项
  - matching 组: passage 清洗为 matching_passage（段落标记 A) 前换行）
  - reading 组: passage 清洗为 passage，按题号范围命名 Passage One/Two
  - 幂等: 材料按 (paper_id, title) upsert，题目按 (paper_id, question_no) 回填 material_id
"""
import re
import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).parent
MAIN_DB = BASE / "cet_mate.db"
REF_DB = BASE / "data" / "exam" / "ref" / "cet4_v2.db"

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-CET6-(\d)(?:-(\d))?\.pdf$")
FOOT = re.compile(r"\s*\d{4}\.\s*\d{1,2}第\d+页\s*/\s*共\d+页(?:（第\d+套）)?\s*")
UNDER = re.compile(r"_{2,}(2[6-9]|3[0-5])_{2,}")
BLANK = re.compile(r"(?<![_\d])\.?(2[6-9]|3[0-5])(?![\d_])")
PARA = re.compile(r"(?<![A-Za-z(])([A-Z])\)\s")


def parse_sets(source_file: str) -> list[tuple[int, int, int]]:
    m = FILE_RE.match(source_file)
    if not m:
        return []
    year, month, first = int(m.group(1)), int(m.group(2)), int(m.group(3))
    second = int(m.group(4)) if m.group(4) else None
    if second:
        return [(year, month, first), (year, month, second)]
    return [(year, month, first)]


def clean_footer(text: str) -> str:
    return FOOT.sub("", text).strip()


def convert_blanks(body: str, nos: list[int]) -> tuple[str, int]:
    out = body
    pos = 0
    converted = 0
    for no in nos:
        pat = re.compile(rf"(?<![_\d])\.?({no})(?![\d_])")
        m = pat.search(out, pos)
        if m:
            token = f"____{no}____"
            out = out[:m.start()] + token + out[m.end():]
            pos = m.start() + len(token)
            converted += 1
    return out, converted


def clean_cloze(passage: str, nos: list[int]) -> str:
    body = ""
    for mark in ("the following passage.", "more than once.", "following the passage."):
        idx = passage.rfind(mark)
        if idx >= 0:
            cand = passage[idx + len(mark):].strip()
            if len(cand) > 200:
                body = cand
                break
    if not body:
        body = passage.strip()
    body = clean_footer(body)
    under = len(UNDER.findall(body))
    if under == len(nos):
        body = UNDER.sub(lambda m: f"____{m.group(1)}____", body)
    else:
        body, converted = convert_blanks(body, nos)
        if converted != len(nos):
            print(f"    警告: 空格标记仅 {converted}/{len(nos)} 处按顺序匹配成功")
    return body


def word_bank_of(ref: sqlite3.Connection, group_id: int) -> str:
    rows = ref.execute(
        "select o.label, o.text from option o join question q on o.question_id=q.id "
        "where q.group_id=? order by o.label limit 15",
        (group_id,),
    ).fetchall()
    if [r[0] for r in rows] != list("ABCDEFGHIJKLMNO"):
        return ""
    return "\n".join(f"{label}. {text}" for label, text in rows)


def clean_matching(passage: str) -> str:
    body = ""
    for mark in ("Answer Sheet 2.", "Answer Sheet2."):
        idx = passage.rfind(mark)
        if idx >= 0:
            body = passage[idx + len(mark):].strip()
            break
    if not body:
        body = passage.strip()
    body = clean_footer(body)
    count = len(PARA.findall(body))
    if count >= 8:
        body = PARA.sub(r"\n\n\1) ", body)
    else:
        print(f"    警告: 段落标记仅 {count} 处，保留原文")
    return body


def passage_title(title: str) -> str:
    if "46" in title and "50" in title:
        return "Passage One"
    if "51" in title and "55" in title:
        return "Passage Two"
    return "Passage"


def upsert_material(main: sqlite3.Connection, paper_id: int, kind: str, title: str, content: str) -> int:
    row = main.execute(
        "select id from materials where paper_id=? and title=?", (paper_id, title)
    ).fetchone()
    if row:
        main.execute("update materials set kind=?, content=? where id=?", (kind, content, row[0]))
        return row[0]
    cur = main.execute(
        "insert into materials (paper_id, kind, title, content) values (?, ?, ?, ?)",
        (paper_id, kind, title, content),
    )
    return cur.lastrowid


KIND_TO_QTYPE = {
    "Cloze Passage": "选词填空",
    "Matching Passage": "长篇阅读匹配",
    "Passage One": "仔细阅读",
    "Passage Two": "仔细阅读",
    "Passage": "仔细阅读",
}


def bind_questions(main: sqlite3.Connection, paper_id: int, material_id: int, nos: list[int], qtype: str) -> int:
    bound = 0
    for no in nos:
        cur = main.execute(
            "update questions set material_id=? where paper_id=? and question_no=? and question_type=?",
            (material_id, paper_id, no, qtype),
        )
        bound += cur.rowcount
    return bound


def run(dry_run: bool) -> None:
    ref = sqlite3.connect(REF_DB)
    main = sqlite3.connect(MAIN_DB)

    groups = ref.execute(
        "select id, source_file, title, group_type, passage from question_group "
        "where source_file like '%CET6%' and group_type in ('reading','cloze','matching') "
        "order by source_file, group_type"
    ).fetchall()

    stats = {"materials": 0, "bound": 0, "warn": 0}
    seen_papers: set[int] = set()

    for gid, source, title, gtype, passage in groups:
        sets = parse_sets(source)
        if not sets:
            stats["warn"] += 1
            print(f"  跳过无法解析的 source_file: {source}")
            continue
        nos = [r[0] for r in ref.execute(
            "select q_number from question where group_id=? order by q_number", (gid,)
        )]

        if gtype == "cloze":
            bank = word_bank_of(ref, gid)
            body = clean_cloze(passage, nos)
            items = ([("Cloze Passage", "cloze_passage", body)] if body else []) + (
                [("Word Bank", "word_bank", bank)] if bank else []
            )
            bind_nos = nos
        elif gtype == "matching":
            body = clean_matching(passage)
            items = ([("Matching Passage", "matching_passage", body)] if body else [])
            bind_nos = nos
        else:
            body = clean_footer(passage)
            items = ([(passage_title(title), "passage", body)] if body else [])
            bind_nos = nos

        if not items:
            stats["warn"] += 1
            print(f"  警告: {source} {gtype} 清洗后无内容，跳过")
            continue

        for year, month, set_no in sets:
            paper = main.execute(
                "select id from exam_papers where exam_type='CET6' and year=? and month=? and set_no=?",
                (year, month, set_no),
            ).fetchone()
            if not paper:
                stats["warn"] += 1
                print(f"  警告: 主库无试卷 {year}-{month} 第{set_no}套（{source}）")
                continue
            pid = paper[0]
            if dry_run:
                stats["materials"] += len(items)
                stats["bound"] += len(bind_nos)
                continue
            for mtitle, kind, content in items:
                mid = upsert_material(main, pid, kind, mtitle, content)
                stats["materials"] += 1
            if gtype == "cloze":
                mid = main.execute(
                    "select id from materials where paper_id=? and title='Cloze Passage'", (pid,)
                ).fetchone()[0]
                stats["bound"] += bind_questions(main, pid, mid, bind_nos, "选词填空")
            else:
                qtype = "长篇阅读匹配" if gtype == "matching" else "仔细阅读"
                for mtitle, _, _ in items:
                    mid = main.execute(
                        "select id from materials where paper_id=? and title=?", (pid, mtitle)
                    ).fetchone()
                    if not mid:
                        continue
                    sub = (
                        [n for n in bind_nos if 46 <= n <= 50] if mtitle == "Passage One"
                        else [n for n in bind_nos if 51 <= n <= 55] if mtitle == "Passage Two"
                        else bind_nos
                    )
                    stats["bound"] += bind_questions(main, pid, mid[0], sub, qtype)
            seen_papers.add(pid)

    if not dry_run:
        main.execute(
            "update questions set material_id=null where exam_type='CET6' "
            "and question_type='听力理解' and material_id is not null"
        )
        main.commit()
    ref.close()
    main.close()

    tag = "预览" if dry_run else "完成"
    print(f"{tag}: 材料 {stats['materials']} 条, 回填题目 {stats['bound']} 道, 警告 {stats['warn']} 次")


if __name__ == "__main__":
    run("--dry-run" in sys.argv)
