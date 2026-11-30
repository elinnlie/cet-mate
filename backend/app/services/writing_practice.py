import json
from collections import defaultdict
from datetime import date

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .. import writing_ai
from ..repositories import writing_practice as repo

DAILY_LIMIT = 20
_calls: dict[tuple[int, date], int] = defaultdict(int)


def _check_limit(user_id: int) -> None:
    key = (user_id, date.today())
    if _calls[key] >= DAILY_LIMIT:
        raise HTTPException(status_code=429, detail="今日 AI 批改次数已用完，请明天再试")
    _calls[key] += 1


def recognize(user_id: int, image_b64: str, api_key: str = "") -> str:
    _check_limit(user_id)
    if not image_b64 or len(image_b64) < 100:
        raise HTTPException(status_code=400, detail="图片内容为空或格式不正确")
    try:
        return writing_ai.recognize_image(image_b64, api_key=api_key)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"图片识别失败：{exc}")


def grade(user_id: int, kind: str, prompt: str, text: str, api_key: str = "") -> dict:
    _check_limit(user_id)
    if kind not in ("writing", "translation"):
        raise HTTPException(status_code=400, detail="类型只能是 writing 或 translation")
    if not text.strip():
        raise HTTPException(status_code=400, detail="作答内容为空")
    try:
        return writing_ai.grade_writing(kind, prompt, text, api_key=api_key)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"批改失败：{exc}")


def grade_stream(user_id: int, kind: str, prompt: str, text: str, api_key: str = ""):
    _check_limit(user_id)
    if kind not in ("writing", "translation"):
        raise HTTPException(status_code=400, detail="类型只能是 writing 或 translation")
    if not text.strip():
        raise HTTPException(status_code=400, detail="作答内容为空")

    def sse(obj: dict) -> str:
        return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"

    def event_stream():
        try:
            for kind_event, payload in writing_ai.grade_writing_stream(kind, prompt, text, api_key=api_key):
                if kind_event == "delta":
                    yield sse({"delta": payload})
                elif kind_event == "done":
                    yield sse({"done": True, **payload})
        except Exception as exc:
            yield sse({"error": f"批改失败：{exc}"})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


def _practice_dict(item) -> dict:
    return {
        "id": item.id,
        "kind": item.kind,
        "prompt": item.prompt,
        "recognized_text": item.recognized_text,
        "result": json.loads(item.result_json),
        "score": item.score,
        "created_at": item.created_at,
    }


def save(db: Session, user_id: int, data: dict) -> dict:
    item = repo.add_practice(
        db,
        user_id,
        data["kind"],
        data["prompt"],
        data["text"],
        json.dumps(data["result"], ensure_ascii=False),
        data.get("score"),
    )
    db.commit()
    db.refresh(item)
    return _practice_dict(item)


def list_all(db: Session, user_id: int) -> list[dict]:
    return [_practice_dict(item) for item in repo.list_practices(db, user_id)]


def get_one(db: Session, user_id: int, practice_id: int) -> dict:
    item = repo.get_practice(db, user_id, practice_id)
    if not item:
        raise HTTPException(status_code=404, detail="记录不存在")
    return _practice_dict(item)
