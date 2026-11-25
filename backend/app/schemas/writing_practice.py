from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RecognizeRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    image: str = Field(alias="image")


class RecognizeResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    text: str


class GradeRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    kind: str = Field(alias="kind")
    prompt: str = Field(alias="prompt")
    text: str = Field(alias="text")


class GradeResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    result: dict[str, Any]
    score: int | None


class PracticeCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    kind: str = Field(alias="kind")
    prompt: str = Field(alias="prompt")
    text: str = Field(alias="text")
    result: dict[str, Any] = Field(alias="result")
    score: int | None = Field(default=None, alias="score")


class PracticeResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    kind: str
    prompt: str
    recognized_text: str = Field(serialization_alias="recognizedText")
    result: dict[str, Any]
    score: int | None
    created_at: datetime = Field(serialization_alias="createdAt")
