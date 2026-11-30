import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..ai import ask_ai, ask_ai_stream
from ..models.vocabulary import UserVocabulary, Vocabulary
from ..repositories import vocabulary as repo

REVIEW_INTERVALS = [1, 2, 4, 7, 15, 30]

BASIC_WORDS_PATH = Path(__file__).resolve().parents[2] / "data" / "basic_words.json"
with BASIC_WORDS_PATH.open(encoding="utf-8") as f:
    BASIC_WORDS = set(json.load(f))

BLEACHED_WORDS = {
    "have", "not", "will", "would", "can", "could", "may", "might", "must",
    "shall", "should", "do", "did", "does", "there", "here", "well", "more",
    "most", "much", "many", "some", "any", "all", "no", "up", "down", "out",
    "off", "only", "just", "so", "such", "very", "too", "also", "even",
    "still", "then", "than", "own", "other", "another", "same",
}

BOOKS = [
    {"key": "cet4_high", "title": "四级高频词", "exam_type": "CET4", "by_frequency": True,
     "description": "按真题出现频次排序，剔除中学已学基础词"},
    {"key": "cet6_high", "title": "六级高频词", "exam_type": "CET6", "by_frequency": True,
     "description": "按真题出现频次排序，剔除中学已学基础词"},
    {"key": "cet4_all", "title": "四级词汇", "exam_type": "CET4", "by_frequency": False,
     "description": "全部四级大纲词，按字母排序"},
    {"key": "cet6_all", "title": "六级词汇", "exam_type": "CET6", "by_frequency": False,
     "description": "全部六级大纲词，按字母排序"},
]

HIGH_FREQ_EXCLUDE = BLEACHED_WORDS | BASIC_WORDS | {"accord"}

PAGE_SIZE = 50


def list_books(db: Session) -> list[dict]:
    result = []
    for book in BOOKS:
        exclude = HIGH_FREQ_EXCLUDE if book["by_frequency"] else set()
        count = repo.count_book_words(db, book["exam_type"], exclude)
        result.append({
            "key": book["key"],
            "title": book["title"],
            "description": book["description"],
            "word_count": count,
        })
    return result


def list_book_words(db: Session, key: str, page: int) -> dict:
    book = next((b for b in BOOKS if b["key"] == key), None)
    if book is None:
        raise HTTPException(status_code=404, detail="单词书不存在")
    if page < 1:
        raise HTTPException(status_code=400, detail="页码不合法")

    exclude = HIGH_FREQ_EXCLUDE if book["by_frequency"] else set()
    total = repo.count_book_words(db, book["exam_type"], exclude)
    rows = repo.list_book_words(
        db,
        book["exam_type"],
        book["by_frequency"],
        exclude,
        (page - 1) * PAGE_SIZE,
        PAGE_SIZE,
    )
    items = []
    for word, occurrence in rows:
        items.append({
            "id": word.id,
            "word": word.word,
            "phonetic": word.phonetic,
            "meaning": word.meaning,
            "example": word.example,
            "frequency": occurrence if book["by_frequency"] else None,
        })
    return {
        "total": total,
        "page": page,
        "page_size": PAGE_SIZE,
        "has_more": page * PAGE_SIZE < total,
        "items": items,
    }


def _to_ms(value: datetime | None) -> int:
    if value is None:
        return 0
    return int(value.timestamp() * 1000)


def _word_out(word: Vocabulary) -> dict:
    return {
        "id": word.id,
        "word": word.word,
        "phonetic": word.phonetic,
        "part_of_speech": word.part_of_speech,
        "meaning": word.meaning,
        "example": word.example,
        "difficulty": word.difficulty,
    }


def _user_word_out(item: UserVocabulary, word: Vocabulary) -> dict:
    return {
        "id": item.id,
        "word": word.word,
        "phonetic": word.phonetic,
        "meaning": word.meaning,
        "mastery_level": item.mastery_level,
        "review_count": item.review_count,
        "added_at": _to_ms(item.created_at),
    }


def search_words(db: Session, keyword: str) -> list[dict]:
    return [_word_out(w) for w in repo.search_words(db, keyword)]


def add_word(db: Session, user_id: int, word_id: int) -> dict:
    word = repo.get_word(db, word_id)
    if word is None:
        raise HTTPException(status_code=404, detail="词库中没有这个词")

    if repo.get_user_word(db, user_id, word_id):
        raise HTTPException(status_code=400, detail="该词已在生词本中")

    item = repo.add_user_word(db, user_id, word_id)
    return _user_word_out(item, word)


def list_my_words(db: Session, user_id: int) -> list[dict]:
    items = repo.list_user_words(db, user_id)
    result = []
    for item in items:
        word = repo.get_word(db, item.vocabulary_id)
        if word:
            result.append(_user_word_out(item, word))
    return result


def remove_word(db: Session, user_id: int, word_id: int) -> None:
    item = repo.get_user_word(db, user_id, word_id)
    if item is None:
        raise HTTPException(status_code=404, detail="生词本里没有这个词")
    repo.delete_user_word(db, item)


DEFAULT_BOOK = "cet4_high"


def _valid_book(key: str | None) -> dict:
    book = next((b for b in BOOKS if b["key"] == key), None)
    if book is None:
        raise HTTPException(status_code=400, detail="词书不存在")
    return book


def get_settings(db: Session, user_id: int) -> dict:
    profile = repo.ensure_profile(db, user_id)
    return {
        "daily_new_word_goal": profile.daily_new_word_goal,
        "word_book": profile.word_book or DEFAULT_BOOK,
    }


def update_settings(db: Session, user_id: int, goal: int, word_book: str) -> dict:
    if goal < 1 or goal > 200:
        raise HTTPException(status_code=400, detail="每日新词目标应在 1 到 200 之间")
    _valid_book(word_book)
    profile = repo.ensure_profile(db, user_id)
    repo.update_goal(db, profile, goal)
    repo.update_word_book(db, profile, word_book)
    return {"daily_new_word_goal": goal, "word_book": word_book}


def get_or_create_today_session(db: Session, user_id: int) -> dict:
    today = date.today()
    profile = repo.ensure_profile(db, user_id)
    session = repo.get_session_by_date(db, user_id, today)

    if session is None:
        session = repo.create_session(db, user_id, today, profile.daily_new_word_goal)
        book = _valid_book(profile.word_book or DEFAULT_BOOK)
        exclude = HIGH_FREQ_EXCLUDE if book["by_frequency"] else set()
        new_words = repo.pick_new_words(
            db, user_id, book["exam_type"], session.new_word_target,
            book["by_frequency"], exclude,
        )
        review_items = repo.pick_review_words(db, user_id, today)

        order = 0
        for word in new_words:
            repo.ensure_user_word(db, user_id, word.id)
            repo.add_session_item(db, session.id, word.id, "new", order)
            order += 1
        for item in review_items:
            repo.add_session_item(db, session.id, item.vocabulary_id, "review", order)
            order += 1

    return _session_out(db, session)


def get_today_session(db: Session, user_id: int) -> dict:
    session = repo.get_session_by_date(db, user_id, date.today())
    if session is None:
        raise HTTPException(status_code=404, detail="今天还没有生成学习任务")
    return _session_out(db, session)


def _session_out(db: Session, session) -> dict:
    items = repo.list_session_items(db, session.id)
    result = []
    for item in items:
        word = repo.get_word(db, item.vocabulary_id)
        if word is None:
            continue
        uv = repo.get_user_word(db, session.user_id, item.vocabulary_id)
        result.append(
            {
                "id": item.id,
                "word_id": word.id,
                "word": word.word,
                "phonetic": word.phonetic,
                "meaning": word.meaning,
                "example": word.example,
                "item_type": item.item_type,
                "status": item.status,
                "mastery_level": uv.mastery_level if uv else 0,
            }
        )
    return {
        "id": session.id,
        "study_date": session.study_date.isoformat(),
        "new_word_target": session.new_word_target,
        "status": session.status,
        "items": result,
    }


def submit_review(db: Session, user_id: int, session_item_id: int, is_correct: bool) -> dict:
    item = repo.get_session_item(db, session_item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="任务单词不存在")

    session = repo.get_session(db, item.session_id)
    if session is None or session.user_id != user_id:
        raise HTTPException(status_code=404, detail="任务单词不存在")

    if item.status == "completed":
        raise HTTPException(status_code=400, detail="这个词今天已经检测过了")

    user_word = repo.get_user_word(db, user_id, item.vocabulary_id)
    if user_word is None:
        user_word = repo.ensure_user_word(db, user_id, item.vocabulary_id)

    mastery = user_word.mastery_level
    mastery = min(mastery + 1, len(REVIEW_INTERVALS) - 1) if is_correct else 0
    days = REVIEW_INTERVALS[mastery]
    next_review = datetime.now() + timedelta(days=days)

    repo.add_review(db, user_word.id, is_correct)
    repo.save_user_word_progress(db, user_word, mastery, next_review)
    repo.complete_session_item(db, item)

    return {
        "mastery_level": mastery,
        "review_count": user_word.review_count,
        "next_review_at": _to_ms(next_review),
    }


def generate_article(db: Session, user_id: int, api_key: str = "") -> dict:
    session = repo.get_session_by_date(db, user_id, date.today())
    if session is None:
        raise HTTPException(status_code=404, detail="今天还没有生成学习任务")

    existing = repo.get_latest_article(db, session.id)
    if existing and existing.status == "completed":
        return _article_out(db, existing)

    items = repo.list_session_items(db, session.id)
    words = []
    for item in items:
        word = repo.get_word(db, item.vocabulary_id)
        if word:
            words.append(word)
    if not words:
        raise HTTPException(status_code=400, detail="今天没有可生成文章的单词")

    article = repo.create_article(db, session.id)
    word_list = "\n".join(
        f"- {w.word} ({w.part_of_speech or '词性不限'}): {w.meaning}" for w in words
    )
    prompt = (
        "你是一位英语老师，请写一篇 250 词左右的英文短文，"
        "主题贴近校园或日常生活，语言自然流畅。\n"
        "要求：尽可能自然地把下面所有单词都用上，不要用列表，不要逐词解释，"
        "用加粗标记每个用到的目标词。\n\n目标词：\n" + word_list
    )

    try:
        content = ask_ai(prompt, api_key=api_key)
        title = "今日目标词阅读"
        repo.update_article(db, article, title, content, "deepseek-flash")
    except Exception as exc:
        article.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=f"文章生成失败：{exc}")

    plain = re.sub(r"\*\*|#|\*", "", content)
    for word in words:
        occurrences = len(re.findall(rf"\b{re.escape(word.word)}\b", plain, re.IGNORECASE))
        repo.add_article_word(db, article.id, word.id, occurrences > 0, occurrences)

    return _article_out(db, article)


def _sse(obj: dict) -> str:
    return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"


def generate_article_stream(db: Session, user_id: int, api_key: str = ""):
    session = repo.get_session_by_date(db, user_id, date.today())
    if session is None:
        raise HTTPException(status_code=404, detail="今天还没有生成学习任务")

    existing = repo.get_latest_article(db, session.id)
    if existing and existing.status == "completed":
        return iter([_sse({"done": True, "article": _article_out(db, existing)})])

    items = repo.list_session_items(db, session.id)
    words = []
    for item in items:
        word = repo.get_word(db, item.vocabulary_id)
        if word:
            words.append(word)
    if not words:
        raise HTTPException(status_code=400, detail="今天没有可生成文章的单词")

    article = repo.create_article(db, session.id)
    word_list = "\n".join(
        f"- {w.word} ({w.part_of_speech or '词性不限'}): {w.meaning}" for w in words
    )
    prompt = (
        "你是一位英语老师，请写一篇 250 词左右的英文短文，"
        "主题贴近校园或日常生活，语言自然流畅。\n"
        "要求：尽可能自然地把下面所有单词都用上，不要用列表，不要逐词解释，"
        "用加粗标记每个用到的目标词。\n\n目标词：\n" + word_list
    )

    def event_stream():
        full = ""
        try:
            for delta in ask_ai_stream(prompt, api_key=api_key):
                full += delta
                yield _sse({"delta": delta})
        except Exception as exc:
            article.status = "failed"
            db.commit()
            yield _sse({"error": f"文章生成失败：{exc}"})
            return

        repo.update_article(db, article, "今日目标词阅读", full, "deepseek-flash")
        plain = re.sub(r"\*\*|#|\*", "", full)
        for word in words:
            occurrences = len(re.findall(rf"\b{re.escape(word.word)}\b", plain, re.IGNORECASE))
            repo.add_article_word(db, article.id, word.id, occurrences > 0, occurrences)
        yield _sse({"done": True, "article": _article_out(db, article)})

    return event_stream()


def get_article(db: Session, user_id: int, article_id: int) -> dict:
    article = repo.get_article(db, article_id)
    if article is None:
        raise HTTPException(status_code=404, detail="文章不存在")
    session = repo.get_session(db, article.session_id)
    if session is None or session.user_id != user_id:
        raise HTTPException(status_code=404, detail="文章不存在")
    return _article_out(db, article)


def _article_out(db: Session, article) -> dict:
    links = repo.list_article_words(db, article.id)
    result = []
    for link in links:
        word = repo.get_word(db, link.vocabulary_id)
        if word:
            result.append(
                {
                    "word": word.word,
                    "appeared": link.appeared,
                    "occurrence_count": link.occurrence_count,
                }
            )
    return {
        "id": article.id,
        "title": article.title,
        "content": article.content,
        "status": article.status,
        "model": article.model,
        "words": result,
    }


def add_wrong_word(db: Session, user_id: int, word_id: int, note: str | None) -> dict:
    word = repo.get_word(db, word_id)
    if word is None:
        raise HTTPException(status_code=404, detail="词库中没有这个词")
    if repo.get_wrong_word(db, user_id, word_id):
        raise HTTPException(status_code=400, detail="该词已在易错词本中")
    item = repo.add_wrong_word(db, user_id, word_id, note)
    return _wrong_word_out(item, word)


def list_wrong_words(db: Session, user_id: int) -> list[dict]:
    result = []
    for item in repo.list_wrong_words(db, user_id):
        word = repo.get_word(db, item.vocabulary_id)
        if word:
            result.append(_wrong_word_out(item, word))
    return result


def remove_wrong_word(db: Session, user_id: int, word_id: int) -> None:
    item = repo.get_wrong_word(db, user_id, word_id)
    if item is None:
        raise HTTPException(status_code=404, detail="易错词本里没有这个词")
    repo.delete_wrong_word(db, item)


def _wrong_word_out(item, word: Vocabulary) -> dict:
    return {
        "id": item.id,
        "word_id": word.id,
        "word": word.word,
        "meaning": word.meaning,
        "note": item.note,
        "created_at": _to_ms(item.created_at),
    }
