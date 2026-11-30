from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FeedbackCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    kind: str = Field(alias="kind")
    content: str = Field(alias="content")
    contact: str | None = Field(default=None, alias="contact")


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    userId: int = Field(alias="user_id")
    username: str
    kind: str
    content: str
    contact: str | None
    status: str
    resolution: str | None
    createdAt: datetime = Field(alias="created_at")


class PublicFeedbackResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    kind: str
    content: str
    status: str
    resolution: str | None
    createdAt: datetime = Field(alias="created_at")


class StatusUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    status: str = Field(alias="status")
    resolution: str | None = Field(default=None, alias="resolution")
