import argparse
import os
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.ai import ask_ai
from app.db import SessionLocal
from app.models.question import Material
from app.services.translation_seed import SEED_PATH, content_key

API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()

PROMPT = (
    "把下面这篇英语短文翻译成中文。要求：\n"
    "1. 保留原文的段落，段落之间空一行；\n"
    "2. 译文通顺自然，符合中文表达习惯，不要逐词硬译；\n"
    "3. 只输出译文，不要加任何解释、标题或英文原文。\n\n"
)


def translate(material_id: int, content: str) -> tuple[int, str | None]:
    for attempt in range(2):
        try:
            text = ask_ai(PROMPT + content, api_key=API_KEY).strip()
            if text:
                return material_id, text
        except Exception as exc:
            if attempt == 1:
                print(f"  [失败] material {material_id}: {type(exc).__name__}", flush=True)
        time.sleep(1)
    return material_id, None


def export(db) -> int:
    rows = db.query(Material).filter(Material.translation.isnot(None)).all()
    items = {
        content_key(m.content): m.translation
        for m in rows
        if m.content and m.translation
    }
    SEED_PATH.parent.mkdir(parents=True, exist_ok=True)
    SEED_PATH.write_text(
        json.dumps({"_note": "考研/四六级阅读译文种子，key 为原文 sha1，供无 API Key 环境回填", "items": items},
                   ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    return len(items)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    db = SessionLocal()
    todo = (
        db.query(Material)
        .filter((Material.translation.is_(None)) | (Material.translation == ""))
        .filter(Material.content != "")
        .order_by(Material.id)
        .all()
    )
    if args.limit:
        todo = todo[: args.limit]
    print(f"待生成 {len(todo)} 篇，并发 {args.workers}", flush=True)

    done = 0
    started = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(translate, m.id, m.content): m.id for m in todo}
        by_id = {m.id: m for m in todo}
        for fut in as_completed(futures):
            material_id, text = fut.result()
            if not text:
                continue
            by_id[material_id].translation = text
            db.commit()
            done += 1
            print(f"  [{done}/{len(todo)}] material {material_id} ok ({time.time() - started:.0f}s)", flush=True)

    total = export(db)
    db.close()
    print(f"完成 {done}/{len(todo)}，耗时 {time.time() - started:.0f}s，种子文件共 {total} 条 -> {SEED_PATH}", flush=True)
    return 0 if done == len(todo) else 1


if __name__ == "__main__":
    sys.exit(main())
