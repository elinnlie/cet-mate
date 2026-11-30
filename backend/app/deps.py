from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWTError
from sqlalchemy.orm import Session

from .db import get_db
from .repositories.user import get_by_id
from .security import decode_access_token

security = HTTPBearer(auto_error=False)


def require_ai_key(x_ai_key: str | None = Header(default=None, alias="X-AI-Key")) -> str:
    if not x_ai_key or not x_ai_key.strip():
        raise HTTPException(status_code=428, detail="请先在设置里填写你的 AI Key")
    return x_ai_key.strip()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="未登录")

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (PyJWTError, KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="登录已失效")

    user = get_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="登录已失效")

    return user
