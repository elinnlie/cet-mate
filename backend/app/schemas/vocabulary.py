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


class SettingsResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    daily_new_word_goal: int = Field(serialization_alias="dailyNewWordGoal")
    word_book: str = Field(serialization_alias="wordBook")


class SettingsRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    daily_new_word_goal: int = Field(alias="dailyNewWordGoal")
    word_book: str = Field(alias="wordBook")


class SessionItemResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    word_id: int = Field(serialization_alias="wordId")
    word: str
    phonetic: str | None
    meaning: str
    example: str | None
    item_type: str = Field(serialization_alias="itemType")
    status: str
    mastery_level: int = Field(serialization_alias="masteryLevel")


class SessionResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    study_date: str = Field(serialization_alias="studyDate")
    new_word_target: int = Field(serialization_alias="newWordTarget")
    status: str
    items: list[SessionItemResponse]


class ReviewRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    session_item_id: int = Field(alias="sessionItemId")
    is_correct: bool = Field(alias="isCorrect")


class ReviewResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    mastery_level: int = Field(serialization_alias="masteryLevel")
    review_count: int = Field(serialization_alias="reviewCount")
    next_review_at: int = Field(serialization_alias="nextReviewAt")


class ArticleWordResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    word: str
    appeared: bool
    occurrence_count: int = Field(serialization_alias="occurrenceCount")


class ArticleResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    title: str | None
    content: str | None
    status: str
    model: str | None
    words: list[ArticleWordResponse]


class WrongWordRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    word_id: int = Field(alias="wordId")
    note: str | None = None


class WrongWordResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    word_id: int = Field(serialization_alias="wordId")
    word: str
    meaning: str
    note: str | None
    created_at: int = Field(serialization_alias="createdAt")


class BookResponse(BaseModel):
    key: str
    title: str
    description: str
    word_count: int = Field(serialization_alias="wordCount")


class BookWordItem(BaseModel):
    id: int
    word: str
    phonetic: str | None
    meaning: str
    example: str | None
    frequency: int | None


class BookWordsResponse(BaseModel):
    total: int
    page: int
    page_size: int = Field(serialization_alias="pageSize")
    has_more: bool = Field(serialization_alias="hasMore")
    items: list[BookWordItem]
