"""听力音频流接口，支持 HTTP Range 以便拖动进度。"""
import json
import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from jwt import PyJWTError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..repositories.user import get_by_id
from ..security import decode_access_token

router = APIRouter(prefix="/api/audio", tags=["audio"])


def _user_from_query(request: Request, db: Session):
    token = request.query_params.get("token")
    if not token:
        raise HTTPException(status_code=401, detail="未登录")
    try:
        payload = decode_access_token(token)
        user = get_by_id(db, int(payload["sub"]))
    except (PyJWTError, ValueError, KeyError):
        raise HTTPException(status_code=401, detail="登录已失效")
    if user is None:
        raise HTTPException(status_code=401, detail="登录已失效")
    return user

AUDIO_DIR = Path(__file__).parent.parent.parent / "data" / "exam" / "audio"
NAME_RE = re.compile(r"^[A-Za-z0-9_]+\.mp3$", re.I)
CHUNK = 64 * 1024


_MAP_CACHE: dict[str, str] | None = None
_MAP_MTIME: float = -1.0


def _audio_map() -> dict[str, str]:
    """按文件修改时间缓存映射表，避免每次拖进度条都重读 JSON。"""
    global _MAP_CACHE, _MAP_MTIME
    path = AUDIO_DIR / "mapping.json"
    if not path.is_file():
        return {}
    mtime = path.stat().st_mtime
    if _MAP_CACHE is not None and mtime == _MAP_MTIME:
        return _MAP_CACHE
    data = json.loads(path.read_text(encoding="utf-8"))
    _MAP_CACHE, _MAP_MTIME = data, mtime
    return data


KEY_RE = re.compile(r"^(CET[46]-)?(\d{4})-(\d{1,2})-(\d{1,2})$", re.I)


def _normalize_key(key: str) -> str:
    """兼容 CET4 裸 key 与 CET6 前缀 key，统一补零、前缀大写。"""
    m = KEY_RE.match(key)
    if not m:
        return key
    prefix = (m.group(1) or "").upper()
    return f"{prefix}{int(m.group(2)):04d}-{int(m.group(3)):02d}-{int(m.group(4))}"


@router.get("/papers/{key}")
def stream_audio(key: str, request: Request, db: Session = Depends(get_db)):
    _user_from_query(request, db)
    key = _normalize_key(key)
    name = _audio_map().get(key)
    if not name or not NAME_RE.match(name):
        raise HTTPException(status_code=404, detail="该卷暂无听力音频")
    path = AUDIO_DIR / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="音频文件缺失")

    size = path.stat().st_size
    start, end = 0, size - 1
    range_header = request.headers.get("range")
    if range_header:
        m = re.match(r"bytes=(\d+)-(\d*)", range_header)
        if m:
            start = int(m.group(1))
            if m.group(2):
                end = min(int(m.group(2)), size - 1)
            if start >= size or start > end:
                raise HTTPException(status_code=416, detail="Range 超出范围")

    def stream():
        with open(path, "rb") as f:
            f.seek(start)
            remaining = end - start + 1
            while remaining > 0:
                chunk = f.read(min(CHUNK, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(end - start + 1),
        "Content-Type": "audio/mpeg",
    }
    if range_header:
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
        return StreamingResponse(stream(), status_code=206, headers=headers)
    return StreamingResponse(stream(), status_code=200, headers=headers)


@router.get("/status")
def audio_status(user=Depends(get_current_user)):
    mapping = _audio_map()
    return {key: (AUDIO_DIR / name).is_file() for key, name in mapping.items()}
