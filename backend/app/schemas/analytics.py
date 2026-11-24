from pydantic import BaseModel, ConfigDict, Field


class TypeAccuracy(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    question_type: str = Field(serialization_alias="questionType")
    total: int
    correct: int
    accuracy: float


class OverviewResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    learned_words: int = Field(serialization_alias="learnedWords")
    mastered_words: int = Field(serialization_alias="masteredWords")
    active_days: int = Field(serialization_alias="activeDays")
    total_answers: int = Field(serialization_alias="totalAnswers")
    accuracy: float
    type_accuracy: list[TypeAccuracy] = Field(serialization_alias="typeAccuracy")
    study_time: int | None = Field(serialization_alias="studyTime")
    level_prediction: str | None = Field(serialization_alias="levelPrediction")
