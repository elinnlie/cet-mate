"""修复 2026-06 CET6 卷阅读材料串篇：用参考库正确原文覆盖被网页页眉污染的两篇材料。"""
import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
MAIN = BASE / "cet_mate.db"
REF = BASE / "data" / "exam" / "ref" / "cet4_v2.db"

# (主库 material id, 参考库 question_group id, 期望标题)
FIXES = [
    (272, 1130, "Passage One"),
    (273, 1131, "Passage Two"),
]


def clean(text: str) -> str:
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    return "\n\n".join(paras)


def main():
    dry = "--dry-run" in sys.argv
    ref = sqlite3.connect(REF)
    ref.row_factory = sqlite3.Row
    target = sqlite3.connect(MAIN)
    target.row_factory = sqlite3.Row

    try:
        for mid, gid, title in FIXES:
            row = ref.execute("SELECT passage FROM question_group WHERE id=?", (gid,)).fetchone()
            text = clean(row["passage"])
            cur = target.execute("SELECT title FROM materials WHERE id=?", (mid,)).fetchone()
            print(
                f"[{'预览' if dry else '修复'}] material id={mid} "
                f"{cur['title']!r} -> {title!r}; "
                f"新正文长{len(text)} 段落{len(text.split(chr(10)*2))} "
                f"开头={text[:60]!r}"
            )
            assert "懒笔记" not in text and "lazynote" not in text
            if not dry:
                target.execute(
                    "UPDATE materials SET title=?, content=? WHERE id=?",
                    (title, text, mid),
                )
        if not dry:
            target.commit()
            print("完成。")
    finally:
        ref.close()
        target.close()


if __name__ == "__main__":
    main()
