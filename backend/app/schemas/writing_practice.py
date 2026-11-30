from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RecognizeRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    # base64 后的手写图片。8MB 字符约等于 6MB 原图，足够两张 A4 手写稿
    image: str = Field(alias="image", min_length=16, max_length=8_000_000)


class RecognizeResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    text: str


class GradeRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    kind: str = Field(alias="kind", max_length=20)
    prompt: str = Field(alias="prompt", max_length=5_000)
    text: str = Field(alias="text", min_length=1, max_length=20_000)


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
