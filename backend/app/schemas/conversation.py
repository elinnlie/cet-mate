from pydantic import BaseModel, ConfigDict


class ConversationCreate(BaseModel):
    pass


class ConversationResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    title: str
    created_at: int
    updated_at: int


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    status: str
    created_at: int


class MessageCreate(BaseModel):
    content: str
