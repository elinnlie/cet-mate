from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models.vocabulary import UserVocabulary, Vocabulary
from ..repositories import vocabulary as repo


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
