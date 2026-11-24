from pydantic import BaseModel, ConfigDict, Field


class WordResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    word: str
    phonetic: str | None
    part_of_speech: str | None = Field(serialization_alias="partOfSpeech")
    meaning: str
    example: str | None
    difficulty: int | None


class AddWordRequest(BaseModel):
    word_id: int = Field(alias="wordId")
    model_config = ConfigDict(populate_by_name=True)


class UserWordResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    word: str
    phonetic: str | None
    meaning: str
    mastery_level: int = Field(serialization_alias="masteryLevel")
    review_count: int = Field(serialization_alias="reviewCount")
    added_at: int = Field(serialization_alias="addedAt")
