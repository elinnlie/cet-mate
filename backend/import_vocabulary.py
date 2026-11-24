import argparse
import json
from pathlib import Path

from app.db import SessionLocal
from app.models.vocabulary import UserVocabulary, Vocabulary, VocabularyFrequency

DATA_FILE = Path(__file__).parent / "data" / "cet_reranked.json"
SKIP_CATEGORIES = {"数词、代词与限定词", "介词、连词与功能词"}
CEFR_LEVEL = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6}


def load_words():
    doc = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    key = next(k for k, v in doc.items() if isinstance(v, list))
    return doc[key]


def pick_words(words, limit4, limit6):
    candidates = [w for w in words if w["分类名称"] not in SKIP_CATEGORIES]
    cet4 = [w for w in candidates if not w["六级"]][:limit4]
    cet6 = [w for w in candidates if w["六级"]][:limit6]
    return cet4, cet6


def reset_vocabulary(db):
    if db.query(UserVocabulary).count() > 0:
        raise RuntimeError("词库已被用户的生词本引用，拒绝清空")
    db.query(VocabularyFrequency).delete()
    db.query(Vocabulary).delete()
    db.commit()
    print("已清空旧词库")


def make_example(word):
    sentence = word.get("例句") or ""
    translation = word.get("例句翻译") or ""
    if sentence and translation:
        return f"{sentence}\n{translation}"
    return sentence or translation or None


def import_group(db, words, exam_type, source):
    added_words = 0
    added_freq = 0
    for item in words:
        entry = db.query(Vocabulary).filter(Vocabulary.word == item["单词"]).first()
        if entry is None:
            entry = Vocabulary(
                word=item["单词"],
                phonetic=item.get("英式音标"),
                part_of_speech=None,
                meaning=item.get("释义") or "",
                example=make_example(item),
                difficulty=CEFR_LEVEL.get(item.get("CEFR等级")),
            )
            db.add(entry)
            db.flush()
            added_words += 1

        exists = (
            db.query(VocabularyFrequency)
            .filter(
                VocabularyFrequency.vocabulary_id == entry.id,
                VocabularyFrequency.exam_type == exam_type,
            )
            .first()
        )
        if exists is None:
            db.add(
                VocabularyFrequency(
                    vocabulary_id=entry.id,
                    exam_type=exam_type,
                    occurrence_count=item["词频"],
                    source=source,
                )
            )
            added_freq += 1
    return added_words, added_freq


def run(limit4, limit6, reset):
    db = SessionLocal()
    try:
        if reset:
            reset_vocabulary(db)

        words = load_words()
        cet4, cet6 = pick_words(words, limit4, limit6)
        source = "CETVocabulary 真题语料词频 · 智能重排版"

        a1, f1 = import_group(db, cet4, "CET4", source)
        a2, f2 = import_group(db, cet6, "CET6", source)
        db.commit()

        print(f"四级：选入 {len(cet4)} 词，新增词 {a1}，新增词频 {f1}")
        print(f"六级：选入 {len(cet6)} 词，新增词 {a2}，新增词频 {f2}")
        print(f"词库总数 {db.query(Vocabulary).count()} | 词频记录 {db.query(VocabularyFrequency).count()}")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="导入四六级高频词库")
    parser.add_argument("--limit4", type=int, default=2000, help="四级词数量，默认 2000")
    parser.add_argument("--limit6", type=int, default=1200, help="六级词数量，默认 1200")
    parser.add_argument("--reset", action="store_true", help="清空词库后重新导入")
    args = parser.parse_args()
    run(args.limit4, args.limit6, args.reset)
