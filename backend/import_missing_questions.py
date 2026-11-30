"""从参考库补齐主库中只有题号+答案的空题（题干/选项/解析）。

用法:
  python import_missing_questions.py           # 正式执行
  python import_missing_questions.py --dry-run # 只看会改多少，不写库

规则:
  - 只补 content 为空的题，已有题干的一律不动（幂等、可重复跑）
  - 卷键按 (year, month, set_no) 拼；2022-09 / 2023-03 的第 2、3 套在参考库里是合卷文件
  - 选项从参考库 option 表按题目 id 取，已存在的 label 不重复插入
"""
import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).parent
MAIN_DB = BASE / "cet_mate.db"
REF_DB = BASE / "data" / "exam" / "ref" / "cet4_v2.db"

MERGED_SETS = {(2022, 9), (2023, 3)}


def ref_key(year: int, month: int, set_no: int) -> str:
    if (year, month) in MERGED_SETS and set_no in (2, 3):
        return f"{year}-{month:02d}-CET4-2-3.pdf"
    return f"{year}-{month:02d}-CET4-{set_no}.pdf"


def build_ref_index(ref: sqlite3.Connection) -> dict:
    index = {}
    for qid, source, no, content, answer, explanation, group_id in ref.execute(
        "select id, source_file, q_number, content, correct_answer, explanation, group_id from question"
    ):
        index[(source, no)] = (qid, content, answer, explanation, group_id)
    options = {}
    for qid, label, text in ref.execute("select question_id, label, text from option"):
        options.setdefault(qid, []).append((label, text))
    return index, options


def run(dry_run: bool) -> None:
    ref = sqlite3.connect(REF_DB)
    main = sqlite3.connect(MAIN_DB)
    index, options = build_ref_index(ref)

    rows = main.execute(
        "select q.id, p.year, p.month, p.set_no, q.question_no "
        "from questions q join exam_papers p on q.paper_id = p.id "
        "where q.content is null or trim(q.content) = ''"
    ).fetchall()

    filled = skipped = 0
    opt_added = 0
    missing = []

    try:
        for qid, year, month, set_no, no in rows:
            hit = index.get((ref_key(year, month, set_no), no))
            if not hit:
                missing.append((year, month, set_no, no))
                skipped += 1
                continue

            ref_qid, content, answer, explanation, group_id = hit
            if dry_run:
                filled += 1
                opt_added += len(options.get(ref_qid, []))
                continue

            main.execute(
                "update questions set content = ? where id = ? and (content is null or trim(content) = '')",
                (content, qid),
            )
            # 主库已有答案，不覆盖；只有主库答案为空时才从参考库补
            main.execute(
                "update questions set answer = ? where id = ? and (answer is null or trim(answer) = '')",
                (answer, qid),
            )
            exists = {
                r[0]
                for r in main.execute(
                    "select option_label from question_options where question_id = ?", (qid,)
                )
            }
            for label, text in options.get(ref_qid, []):
                if label not in exists:
                    main.execute(
                        "insert into question_options (question_id, option_label, option_content) values (?, ?, ?)",
                        (qid, label, text),
                    )
                    opt_added += 1
            filled += 1

        if not dry_run:
            main.commit()
    finally:
        main.close()
        ref.close()

    print(f"{'预览' if dry_run else '完成'}: 补题干 {filled} 道, 补选项 {opt_added} 个, 跳过 {skipped} 道")
    if missing:
        print("未能匹配:")
        for item in missing[:20]:
            print(" ", item)


if __name__ == "__main__":
    run("--dry-run" in sys.argv)
