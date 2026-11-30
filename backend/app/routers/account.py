"""个人数据导出：让用户能把自己的学习记录带走。

数据库放在服务器上，用户看不见也拿不走。一旦停止维护或者换服务，
里面的错题本、计划、写作记录就全没了。这个接口是唯一的逃生通道。
"""
import json
from datetime import datetime

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models.conversation import Conversation, Message
from ..models.feedback import Feedback
from ..models.question import StudyRecord, WrongQuestion
from ..models.study_plan import StudyPlan, StudyTask
from ..models.user import ExamGoal, User, UserProfile
from ..models.vocabulary import (
    UserVocabulary,
    UserWrongVocabulary,
    Vocabulary,
    VocabularySession,
    VocabularySessionItem,
)
from ..models.writing_practice import WritingPractice

router = APIRouter(prefix="/api/me", tags=["me"])


def _dump(objects) -> list[dict]:
    return [
        {column.name: getattr(obj, column.name) for column in obj.__table__.columns} for obj in objects
    ]


@router.get("/export")
def export_my_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversations = db.query(Conversation).filter(Conversation.user_id == user.id).all()
    messages = (
        db.query(Message)
        .filter(Message.conversation_id.in_([c.id for c in conversations]))
        .order_by(Message.id)
        .all()
        if conversations
        else []
    )
    messages_by_conversation: dict[int, list[dict]] = {}
    for item in messages:
        messages_by_conversation.setdefault(item.conversation_id, []).append(_dump([item])[0])

    sessions = db.query(VocabularySession).filter(VocabularySession.user_id == user.id).all()
    session_items = (
        db.query(VocabularySessionItem)
        .filter(VocabularySessionItem.session_id.in_([s.id for s in sessions]))
        .order_by(VocabularySessionItem.id)
        .all()
        if sessions
        else []
    )
    items_by_session: dict[int, list[dict]] = {}
    for item in session_items:
        items_by_session.setdefault(item.session_id, []).append(_dump([item])[0])

    plans = db.query(StudyPlan).filter(StudyPlan.user_id == user.id).all()
    tasks = (
        db.query(StudyTask)
        .filter(StudyTask.plan_id.in_([p.id for p in plans]))
        .order_by(StudyTask.id)
        .all()
        if plans
        else []
    )
    tasks_by_plan: dict[int, list[dict]] = {}
    for task in tasks:
        tasks_by_plan.setdefault(task.plan_id, []).append(_dump([task])[0])

    word_rows = (
        db.query(UserVocabulary, Vocabulary)
        .join(Vocabulary, UserVocabulary.vocabulary_id == Vocabulary.id)
        .filter(UserVocabulary.user_id == user.id)
        .all()
    )
    wrong_word_rows = (
        db.query(UserWrongVocabulary, Vocabulary)
        .join(Vocabulary, UserWrongVocabulary.vocabulary_id == Vocabulary.id)
        .filter(UserWrongVocabulary.user_id == user.id)
        .all()
    )

    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()

    payload = {
        "exportedAt": datetime.now().isoformat(timespec="seconds"),
        "schemaVersion": 1,
        "account": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "createdAt": user.created_at.isoformat() if getattr(user, "created_at", None) else None,
        },
        "profile": _dump([profile])[0] if profile else None,
        "examGoals": _dump(db.query(ExamGoal).filter(ExamGoal.user_id == user.id).all()),
        "studyRecords": _dump(db.query(StudyRecord).filter(StudyRecord.user_id == user.id).all()),
        "wrongQuestions": _dump(db.query(WrongQuestion).filter(WrongQuestion.user_id == user.id).all()),
        "conversations": [
            {**_dump([c])[0], "messages": messages_by_conversation.get(c.id, [])} for c in conversations
        ],
        "vocabulary": [
            {**_dump([uv])[0], "word": vocab.word, "meaning": vocab.meaning} for uv, vocab in word_rows
        ],
        "wrongVocabulary": [
            {**_dump([uv])[0], "word": vocab.word, "meaning": vocab.meaning} for uv, vocab in wrong_word_rows
        ],
        "vocabularySessions": [
            {**_dump([s])[0], "items": items_by_session.get(s.id, [])} for s in sessions
        ],
        "studyPlans": [{**_dump([p])[0], "tasks": tasks_by_plan.get(p.id, [])} for p in plans],
        "writingPractices": _dump(db.query(WritingPractice).filter(WritingPractice.user_id == user.id).all()),
        "feedback": _dump(db.query(Feedback).filter(Feedback.user_id == user.id).all()),
    }

    body = json.dumps(jsonable_encoder(payload), ensure_ascii=False, indent=2)
    filename = f"cet-mate-{user.id}-{datetime.now():%Y%m%d}.json"
    return Response(
        content=body.encode("utf-8"),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
