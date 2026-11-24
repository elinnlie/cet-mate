from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class GoalCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    exam_type: str = Field(alias="examType")
    target_score: int | None = Field(default=None, alias="targetScore")
    exam_date: date | None = Field(default=None, alias="examDate")


class GoalResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    exam_type: str = Field(serialization_alias="examType")
    target_score: int | None = Field(serialization_alias="targetScore")
    exam_date: date | None = Field(serialization_alias="examDate")
    status: str


class PlanTaskResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    task_type: str = Field(serialization_alias="taskType")
    title: str
    scheduled_date: date | None = Field(serialization_alias="scheduledDate")
    status: str


class GeneratePlanRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    goal_id: int = Field(alias="goalId")
    daily_words: int = Field(default=20, alias="dailyWords")
    daily_questions: int = Field(default=10, alias="dailyQuestions")


class PlanResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    title: str
    start_date: date | None = Field(serialization_alias="startDate")
    end_date: date | None = Field(serialization_alias="endDate")
    status: str
    tasks: list[PlanTaskResponse]
