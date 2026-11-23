from pydantic import BaseModel, ConfigDict, Field, field_validator


class ConversationCreate(BaseModel):
    pass


class ConversationResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    title: str
    created_at: int
    updated_at: int


class MessageResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    role: str
    content: str
    status: str
    created_at: int = Field(alias="createdAt")


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=1000)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("消息不能为空")
        return value
