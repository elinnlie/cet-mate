import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import ADMIN_EMAILS, CORS_ORIGINS, IS_PROD, validate_secret_key
from .observability import RequestLogMiddleware, SecurityHeadersMiddleware, setup_logging
from .routers.account import router as account_router
from .routers.conversation import router as conversation_router
from .routers.auth import router as auth_router
from .routers.vocabulary import router as vocabulary_router
from .routers.question import material_router, paper_router, router as question_router
from .routers.analytics import router as analytics_router
from .routers.study_plan import router as study_plan_router
from .routers.audio import router as audio_router
from .routers.writing_practice import router as writing_router
from .routers.feedback import router as feedback_router

validate_secret_key()
setup_logging()

if IS_PROD:
    if not ADMIN_EMAILS:
        print("[cet-mate] 警告：未配置 ADMIN_EMAILS，反馈管理后台将无人可进")
    if not CORS_ORIGINS:
        print("[cet-mate] 提示：未配置 CORS_ORIGINS，按同域部署处理（推荐）")

app = FastAPI()

if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.add_middleware(SecurityHeadersMiddleware, with_csp=IS_PROD)
app.add_middleware(RequestLogMiddleware)

app.include_router(conversation_router)
app.include_router(auth_router)
app.include_router(vocabulary_router)
app.include_router(question_router)
app.include_router(paper_router)
app.include_router(material_router)
app.include_router(analytics_router)
app.include_router(study_plan_router)
app.include_router(audio_router)
app.include_router(writing_router)
app.include_router(feedback_router)
app.include_router(account_router)


@app.get("/healthz")
def healthz():
    return {"ok": True}


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DIST_DIR = Path(os.getenv("STATIC_DIR") or (PROJECT_ROOT / "dist"))

# 开发时不挂静态目录，避免打开 8000 看到旧构建产物以为改的代码没生效
if DIST_DIR.is_dir() and (IS_PROD or os.getenv("STATIC_DIR")):
    app.mount("/", StaticFiles(directory=DIST_DIR, html=True), name="static")
    print(f"[cet-mate] 托管前端静态文件: {DIST_DIR}")
