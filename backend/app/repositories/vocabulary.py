from sqlalchemy.orm import Session

from ..models.vocabulary import Vocabulary, UserVocabulary


def search_words(db: Session, keyword: str, limit: int = 20) -> list[Vocabulary]:
    query = db.query(Vocabulary)
    if keyword:
        query = query.filter(
            (Vocabulary.word.like(f"%{keyword}%"))
            | (Vocabulary.meaning.like(f"%{keyword}%"))
        )
    return query.order_by(Vocabulary.id).limit(limit).all()


def get_word(db: Session, word_id: int) -> Vocabulary | None:
    return db.query(Vocabulary).filter(Vocabulary.id == word_id).first()


def get_user_word(db: Session, user_id: int, word_id: int) -> UserVocabulary | None:
    return (
        db.query(UserVocabulary)
        .filter(
            UserVocabulary.user_id == user_id,
            UserVocabulary.vocabulary_id == word_id,
        )
        .first()
    )


def add_user_word(db: Session, user_id: int, word_id: int) -> UserVocabulary:
    item = UserVocabulary(user_id=user_id, vocabulary_id=word_id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def list_user_words(db: Session, user_id: int) -> list[UserVocabulary]:
    return (
        db.query(UserVocabulary)
        .filter(UserVocabulary.user_id == user_id)
        .order_by(UserVocabulary.id)
        .all()
    )


def delete_user_word(db: Session, item: UserVocabulary) -> None:
    db.delete(item)
    db.commit()
