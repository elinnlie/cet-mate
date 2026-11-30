from fastapi import FastAPI

from .routers.conversation import router as conversation_router
from .routers.auth import router as auth_router
from .routers.vocabulary import router as vocabulary_router
from .routers.question import material_router, paper_router, router as question_router
from .routers.analytics import router as analytics_router
from .routers.study_plan import router as study_plan_router
from .routers.audio import router as audio_router
from .routers.writing_practice import router as writing_router
from .routers.feedback import router as feedback_router

app = FastAPI()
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
