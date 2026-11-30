"""从参考库导入六级真题到主库（题干/选项/答案/解析）。

用法:
  python import_cet6.py --dry-run   # 只看会导入多少，不写库
  python import_cet6.py             # 正式执行

规则:
  - 只处理参考库里 source_file 含 CET6 的题
  - 文件名 YYYY-MM-CET6-{set}.pdf 解析出年月套号；"-2-3"合卷拆成 set2/set3 两份
  - 试卷按 (CET6, year, month, set_no) 建，题目按 (paper_id, question_no) upsert
  - 幂等：重复跑不会重复插入试卷/题目/选项
"""
import re
import sqlite3
import sys
from pathlib import Path

NOW = __import__("datetime").datetime.now().isoformat(sep=" ")

BASE = Path(__file__).parent
MAIN_DB = BASE / "cet_mate.db"
REF_DB = BASE / "data" / "exam" / "ref" / "cet4_v2.db"

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-CET6-(\d)(?:-(\d))?\.pdf$")

SECTION_MAP = {
    "Listening": ("Part II Listening Comprehension", "听力理解"),
    "Listening Comprehension": ("Part II Listening Comprehension", "听力理解"),
    "Reading Section A": ("Part III Reading Comprehension", "选词填空"),
    "Reading Section B": ("Part III Reading Comprehension", "长篇阅读匹配"),
    "Reading Section C": ("Part III Reading Comprehension", "仔细阅读"),
}


def parse_sets(source_file: str) -> list[tuple[int, int, int]]:
    m = FILE_RE.match(source_file)
    if not m:
        return []
    year, month, first = int(m.group(1)), int(m.group(2)), int(m.group(3))
    second = int(m.group(4)) if m.group(4) else None
    if second:
        return [(year, month, first), (year, month, second)]
    return [(year, month, first)]


def get_or_create_paper(main: sqlite3.Connection, year: int, month: int, set_no: int) -> int:
    row = main.execute(
        "select id from exam_papers where exam_type='CET6' and year=? and month=? and set_no=?",
        (year, month, set_no),
    ).fetchone()
    if row:
        return row[0]
    title = f"{year}年{month}月六级第{set_no}套"
    cur = main.execute(
        "insert into exam_papers (exam_type, year, month, title, set_no, total_questions, created_at) "
        "values ('CET6', ?, ?, ?, ?, 0, ?)",
        (year, month, title, set_no, NOW),
    )
    return cur.lastrowid


def run(dry_run: bool) -> None:
    ref = sqlite3.connect(REF_DB)
    main = sqlite3.connect(MAIN_DB)

    options = {}
    for qid, label, text in ref.execute("select question_id, label, text from option"):
        options.setdefault(qid, []).append((label, text))

    rows = ref.execute(
        "select id, source_file, section, q_number, content, correct_answer, explanation "
        "from question where source_file like '%CET6%' order by source_file, q_number"
    ).fetchall()

    papers_created = 0
    questions_upserted = 0
    options_added = 0
    skipped = 0
    created_papers = set()
    try:
        for qid, source, section, no, content, answer, explanation in rows:
            sets = parse_sets(source)
            if not sets:
                skipped += 1
                continue
            sec, qtype = SECTION_MAP.get(section, (section, section))
            for year, month, set_no in sets:
                if dry_run:
                    key = (year, month, set_no)
                    if key not in created_papers:
                        created_papers.add(key)
                        papers_created += 1
                    questions_upserted += 1
                    options_added += len(options.get(qid, []))
                    continue

                paper_id = get_or_create_paper(main, year, month, set_no)
                if (year, month, set_no) not in created_papers:
                    created_papers.add((year, month, set_no))
                    papers_created += 1

                existing = main.execute(
                    "select id from questions where paper_id=? and question_no=?",
                    (paper_id, no),
                ).fetchone()
                if existing:
                    qrow_id = existing[0]
                    main.execute(
                        "update questions set section=?, question_type=?, content=?, answer=?, "
                        "explanation=?, pdf_file=? where id=?",
                        (sec, qtype, content, answer, explanation, source, qrow_id),
                    )
                else:
                    cur = main.execute(
                        "insert into questions (exam_type, year, section, question_type, content, "
                        "answer, explanation, question_no, pdf_file, paper_id, created_at, explanation_source) "
                        "values ('CET6', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ref')",
                        (year, sec, qtype, content, answer, explanation, no, source, paper_id, NOW),
                    )
                    qrow_id = cur.lastrowid
                questions_upserted += 1

                exists = {
                    r[0]
                    for r in main.execute(
                        "select option_label from question_options where question_id=?", (qrow_id,)
                    )
                }
                for label, text in options.get(qid, []):
                    if label not in exists:
                        main.execute(
                            "insert into question_options (question_id, option_label, option_content) "
                            "values (?, ?, ?)",
                            (qrow_id, label, text),
                        )
                        options_added += 1

        if not dry_run:
            for year, month, set_no in created_papers:
                pid = main.execute(
                    "select id from exam_papers where exam_type='CET6' and year=? and month=? and set_no=?",
                    (year, month, set_no),
                ).fetchone()[0]
                cnt = main.execute(
                    "select count(*) from questions where paper_id=?", (pid,)
                ).fetchone()[0]
                main.execute("update exam_papers set total_questions=? where id=?", (cnt, pid))
            main.commit()
    finally:
        main.close()
        ref.close()

    tag = "预览" if dry_run else "完成"
    print(f"{tag}: 试卷 {papers_created} 套, 题目 {questions_upserted} 道, 选项 {options_added} 个, 跳过 {skipped} 道")


if __name__ == "__main__":
    run("--dry-run" in sys.argv)
