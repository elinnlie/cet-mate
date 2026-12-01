"""把听力题占位题干（"Question N"/空）补成组内共享引导句。

四级标准卷题干本来就是组内共享引导句；早期 yoyo 系列导入的四级卷和
六级导入的题干是独立占位符 "Question N"，显示难看且无法按题干分组。
这里按官方分组结构补齐：
- CET4 8 组：新闻 1-2/3-4/5-7、长对话 8-11/12-15、短文 16-18/19-21/22-25
- CET6 7 组：长对话 1-4/5-8、短文 9-12/13-16、讲座 17-19/20-22/23-25

只改占位符，保留真实题干（如 2026-06 六级卷每题有真实问句）。
注意：分组跳转已改为前端按题号区间实现，不依赖题干内容；
本脚本只影响显示效果。

幂等：重跑安全。
用法：python fix_listening_intro.py [--dry-run]
"""
import re
import sqlite3
import sys

DB = "cet_mate.db"

GROUPS = {
    "CET4": [
        (1, 2, "news"), (3, 4, "news"), (5, 7, "news"),
        (8, 11, "conversation"), (12, 15, "conversation"),
        (16, 18, "passage"), (19, 21, "passage"), (22, 25, "passage"),
    ],
    "CET6": [
        (1, 4, "conversation"), (5, 8, "conversation"),
        (9, 12, "passage"), (13, 16, "passage"),
        (17, 19, "recording"), (20, 22, "recording"), (23, 25, "recording"),
    ],
}
KIND_TEXT = {
    "news": "the news report",
    "conversation": "the conversation",
    "passage": "the passage",
    "recording": "the recording",
    "long conversation": "the long conversation",
}
PLACEHOLDER = re.compile(r"^\s*Question\s*\d*\s*$")


def intro_text(lo: int, hi: int, kind: str) -> str:
    joiner = " and " if hi - lo == 1 else " to "
    return f"Questions {lo}{joiner}{hi} are based on {KIND_TEXT[kind]} you have just heard."


def main() -> None:
    dry_run = "--dry-run" in sys.argv
    conn = sqlite3.connect(DB)
    rows = conn.execute(
        """select q.id, q.question_no, p.exam_type
           from questions q join exam_papers p on q.paper_id = p.id
           where p.exam_type in ('CET4', 'CET6') and q.question_type = '听力理解'
             and q.question_no between 1 and 25"""
    ).fetchall()

    updates = []
    for qid, no, exam_type in rows:
        content = conn.execute("select content from questions where id=?", (qid,)).fetchone()[0]
        if content and not PLACEHOLDER.match(content):
            continue
        for lo, hi, kind in GROUPS[exam_type]:
            if lo <= no <= hi:
                text_kind = "long conversation" if exam_type == "CET6" and kind == "conversation" else kind
                updates.append((intro_text(lo, hi, text_kind), qid))
                break

    print(f"待更新 {len(updates)} 题（共扫描 {len(rows)} 题听力）")
    if dry_run:
        for text, qid in updates[:5]:
            print("  示例:", qid, "->", text)
        return
    conn.executemany("update questions set content=? where id=?", updates)
    conn.commit()
    conn.close()
    print("已更新")


if __name__ == "__main__":
    main()
