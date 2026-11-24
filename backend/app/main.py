from fastapi import FastAPI

from .routers.conversation import router as conversation_router
from .routers.auth import router as auth_router
from .routers.vocabulary import router as vocabulary_router

app = FastAPI()
app.include_router(conversation_router)
app.include_router(auth_router)
app.include_router(vocabulary_router)
