"""SQLite 在线备份。

不能直接 cp：如果备份时正好有写入，拷到的可能是写了一半的页，恢复出来是坏库。
sqlite3 的 backup API 会处理锁和一致性，是官方推荐做法。

用法：
    python scripts/backup_db.py                 # 备份到项目根目录 backups/
    python scripts/backup_db.py --keep 30       # 只保留最近 30 份
"""
import argparse
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "cet_mate.db"
DEFAULT_OUT = ROOT.parent / "backups"


def run(src_path: Path, out_dir: Path, keep: int) -> Path:
    if not src_path.is_file():
        raise SystemExit(f"数据库不存在：{src_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"cet_mate-{datetime.now():%Y%m%d-%H%M%S}.db"

    with sqlite3.connect(str(src_path)) as source, sqlite3.connect(str(target)) as dest:
        source.backup(dest)
        check = dest.execute("PRAGMA integrity_check").fetchone()[0]
        if check != "ok":
            target.unlink(missing_ok=True)
            raise SystemExit(f"备份校验失败：{check}")

    old = sorted(out_dir.glob("cet_mate-*.db"))
    for stale in old[: max(0, len(old) - keep)]:
        stale.unlink()

    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="备份 CET Mate 的 SQLite 数据库")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--keep", type=int, default=14, help="保留份数，默认 14")
    args = parser.parse_args()

    target = run(args.db, args.out, args.keep)
    size = target.stat().st_size / 1024 / 1024
    print(f"已备份 {target}（{size:.1f} MB），保留最近 {args.keep} 份")


if __name__ == "__main__":
    sys.exit(main())
