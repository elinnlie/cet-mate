"""把下载好的六级真题 PDF 规整命名并关联到主库试卷。

前置：先运行 import_cet6.py 导入六级题；PDF 已下载为 data/exam/papers/raw_*.pdf。

用法:
  python import_cet6_pdfs.py --dry-run
  python import_cet6_pdfs.py
"""
import re
import shutil
import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).parent
PAPERS_DIR = BASE / "data" / "exam" / "papers"
MAIN_DB = BASE / "cet_mate.db"
SRC_RE = re.compile(r"raw_(\d{4})-(\d{2})-CET6-(\d)(?:-(\d))?\.pdf$")


def run(dry_run: bool) -> None:
    srcs = sorted(PAPERS_DIR.glob("raw_*CET6*.pdf"))
    main = sqlite3.connect(MAIN_DB)
    renamed = linked = 0
    try:
        for src in srcs:
            m = SRC_RE.match(src.name)
            if not m:
                print("文件名不符:", src.name)
                continue
            year, month, first = int(m.group(1)), int(m.group(2)), int(m.group(3))
            second = int(m.group(4)) if m.group(4) else None
            sets = [first] + ([second] if second else [])
            suffix = f"{first}-{second}" if second else str(first)
            dest_name = f"cet6_{year}_{month:02d}_{suffix}.pdf"
            dest = PAPERS_DIR / dest_name

            if not dry_run:
                if not dest.exists():
                    shutil.copy(src, dest)
                renamed += 1
                for s in sets:
                    cur = main.execute(
                        "update exam_papers set source_pdf=? "
                        "where exam_type='CET6' and year=? and month=? and set_no=?",
                        (dest_name, year, month, s),
                    )
                    linked += cur.rowcount
            else:
                renamed += 1
                linked += len(sets)

        if not dry_run:
            main.commit()
    finally:
        main.close()

    tag = "预览" if dry_run else "完成"
    print(f"{tag}: PDF {renamed} 个, 关联试卷 {linked} 套")


if __name__ == "__main__":
    run("--dry-run" in sys.argv)
