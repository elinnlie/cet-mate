from datetime import date, datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models.user import UserProfile
from ..models.vocabulary import (
    UserVocabulary,
    UserWrongVocabulary,
    Vocabulary,
    VocabularyArticle,
    VocabularyArticleWord,
    VocabularyFrequency,
    VocabularyReview,
    VocabularySession,
    VocabularySessionItem,
)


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


def get_profile(db: Session, user_id: int) -> UserProfile | None:
    return db.query(UserProfile).filter(UserProfile.user_id == user_id).first()


def ensure_profile(db: Session, user_id: int) -> UserProfile:
    profile = get_profile(db, user_id)
    if profile is None:
        profile = UserProfile(user_id=user_id, daily_new_word_goal=20)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def update_goal(db: Session, profile: UserProfile, goal: int) -> None:
    profile.daily_new_word_goal = goal
    db.commit()


def update_word_book(db: Session, profile: UserProfile, word_book: str) -> None:
    profile.word_book = word_book
    db.commit()


def update_cet_level(db: Session, profile: UserProfile, level: str) -> None:
    profile.cet_level = level
    db.commit()


def pick_new_words(
    db: Session,
    user_id: int,
    exam_type: str,
    count: int,
    by_frequency: bool,
    exclude: set[str],
) -> list[Vocabulary]:
    learned = db.query(UserVocabulary.vocabulary_id).filter(
        UserVocabulary.user_id == user_id
    )
    query = (
        db.query(Vocabulary)
        .join(VocabularyFrequency, VocabularyFrequency.vocabulary_id == Vocabulary.id)
        .filter(
            VocabularyFrequency.exam_type == exam_type,
            ~Vocabulary.id.in_(learned),
        )
    )
    if exclude:
        query = query.filter(Vocabulary.word.notin_(exclude))
    if by_frequency:
        query = query.order_by(VocabularyFrequency.occurrence_count.desc(), Vocabulary.word)
    else:
        query = query.order_by(func.lower(Vocabulary.word), Vocabulary.word)
    return query.limit(count).all()


def count_book_words(db: Session, exam_type: str, exclude: set[str]) -> int:
    query = (
        db.query(Vocabulary)
        .join(VocabularyFrequency, VocabularyFrequency.vocabulary_id == Vocabulary.id)
        .filter(VocabularyFrequency.exam_type == exam_type)
    )
    if exclude:
        query = query.filter(Vocabulary.word.notin_(exclude))
    return query.count()


def list_book_words(
    db: Session,
    exam_type: str,
    by_frequency: bool,
    exclude: set[str],
    offset: int,
    limit: int,
) -> list[tuple[Vocabulary, int]]:
    query = (
        db.query(Vocabulary, VocabularyFrequency.occurrence_count)
        .join(VocabularyFrequency, VocabularyFrequency.vocabulary_id == Vocabulary.id)
        .filter(VocabularyFrequency.exam_type == exam_type)
    )
    if exclude:
        query = query.filter(Vocabulary.word.notin_(exclude))
    if by_frequency:
        query = query.order_by(
            VocabularyFrequency.occurrence_count.desc(), Vocabulary.word
        )
    else:
        query = query.order_by(func.lower(Vocabulary.word), Vocabulary.word)
    return query.offset(offset).limit(limit).all()


def pick_review_words(db: Session, user_id: int, today: date) -> list[UserVocabulary]:
    return (
        db.query(UserVocabulary)
        .filter(
            UserVocabulary.user_id == user_id,
            UserVocabulary.next_review_at.isnot(None),
            UserVocabulary.next_review_at <= datetime.combine(today, datetime.min.time()),
        )
        .order_by(UserVocabulary.next_review_at)
        .all()
    )


def get_session_by_date(db: Session, user_id: int, study_date: date) -> VocabularySession | None:
    return (
        db.query(VocabularySession)
        .filter(
            VocabularySession.user_id == user_id,
            VocabularySession.study_date == study_date,
        )
        .first()
    )


def create_session(
    db: Session, user_id: int, study_date: date, target: int
) -> VocabularySession:
    session = VocabularySession(
        user_id=user_id, study_date=study_date, new_word_target=target
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def add_session_item(
    db: Session, session_id: int, word_id: int, item_type: str, sort_order: int
) -> VocabularySessionItem:
    item = VocabularySessionItem(
        session_id=session_id,
        vocabulary_id=word_id,
        item_type=item_type,
        sort_order=sort_order,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def list_session_items(db: Session, session_id: int) -> list[VocabularySessionItem]:
    return (
        db.query(VocabularySessionItem)
        .filter(VocabularySessionItem.session_id == session_id)
        .order_by(VocabularySessionItem.sort_order)
        .all()
    )


def get_session_item(db: Session, item_id: int) -> VocabularySessionItem | None:
    return db.query(VocabularySessionItem).filter(VocabularySessionItem.id == item_id).first()


def get_review_by_item(db: Session, item_id: int) -> VocabularyReview | None:
    return db.query(VocabularyReview).filter(VocabularyReview.user_vocabulary_id == item_id).first()


def add_review(db: Session, user_vocabulary_id: int, is_correct: bool) -> VocabularyReview:
    review = VocabularyReview(
        user_vocabulary_id=user_vocabulary_id, is_correct=is_correct
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


def save_user_word_progress(
    db: Session, item: UserVocabulary, mastery: int, next_review: datetime
) -> None:
    item.mastery_level = mastery
    item.review_count += 1
    item.last_review_at = datetime.now()
    item.next_review_at = next_review
    db.commit()


def complete_session_item(db: Session, item: VocabularySessionItem) -> None:
    item.status = "completed"
    db.commit()


def ensure_user_word(db: Session, user_id: int, word_id: int) -> UserVocabulary:
    item = get_user_word(db, user_id, word_id)
    if item is None:
        item = add_user_word(db, user_id, word_id)
    return item


def create_article(db: Session, session_id: int) -> VocabularyArticle:
    article = VocabularyArticle(session_id=session_id, status="generating")
    db.add(article)
    db.commit()
    db.refresh(article)
    return article


def update_article(
    db: Session, article: VocabularyArticle, title: str, content: str, model: str
) -> None:
    article.title = title
    article.content = content
    article.model = model
    article.status = "completed"
    db.commit()


def add_article_word(
    db: Session, article_id: int, word_id: int, appeared: bool, count: int
) -> None:
    db.add(
        VocabularyArticleWord(
            article_id=article_id,
            vocabulary_id=word_id,
            appeared=appeared,
            occurrence_count=count,
        )
    )
    db.commit()


def list_article_words(db: Session, article_id: int) -> list[VocabularyArticleWord]:
    return db.query(VocabularyArticleWord).filter(VocabularyArticleWord.article_id == article_id).all()


def get_article(db: Session, article_id: int) -> VocabularyArticle | None:
    return db.query(VocabularyArticle).filter(VocabularyArticle.id == article_id).first()


def get_latest_article(db: Session, session_id: int) -> VocabularyArticle | None:
    return (
        db.query(VocabularyArticle)
        .filter(VocabularyArticle.session_id == session_id)
        .order_by(VocabularyArticle.id.desc())
        .first()
    )


def get_session(db: Session, session_id: int) -> VocabularySession | None:
    return db.query(VocabularySession).filter(VocabularySession.id == session_id).first()


def add_wrong_word(db: Session, user_id: int, word_id: int, note: str | None) -> UserWrongVocabulary:
    item = UserWrongVocabulary(user_id=user_id, vocabulary_id=word_id, note=note)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_wrong_word(db: Session, user_id: int, word_id: int) -> UserWrongVocabulary | None:
    return (
        db.query(UserWrongVocabulary)
        .filter(
            UserWrongVocabulary.user_id == user_id,
            UserWrongVocabulary.vocabulary_id == word_id,
        )
        .first()
    )


def list_wrong_words(db: Session, user_id: int) -> list[UserWrongVocabulary]:
    return (
        db.query(UserWrongVocabulary)
        .filter(UserWrongVocabulary.user_id == user_id)
        .order_by(UserWrongVocabulary.id.desc())
        .all()
    )


def delete_wrong_word(db: Session, item: UserWrongVocabulary) -> None:
    db.delete(item)
    db.commit()
