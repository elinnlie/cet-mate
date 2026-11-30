from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    pass


class ConversationResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    title: str
    created_at: int = Field(serialization_alias="createdAt")
    updated_at: int = Field(serialization_alias="updatedAt")


class MessageResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    role: str
    content: str
    status: str
    created_at: int = Field(serialization_alias="createdAt")


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4_000)
    questionId: int | None = None
