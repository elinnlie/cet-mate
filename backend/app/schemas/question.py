from pydantic import BaseModel, ConfigDict, Field


class QuestionResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    id: int
    question_no: int = Field(serialization_alias="questionNo")
    exam_type: str = Field(serialization_alias="examType")
    year: int | None
    question_type: str | None = Field(serialization_alias="questionType")
    pdf_file: str | None = Field(serialization_alias="pdfFile")
    page_no: int | None = Field(serialization_alias="pageNo")


class QuestionListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    questions: list[QuestionResponse]
    total: int


class SubmitAnswerItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    question_id: int = Field(alias="questionId")
    answer: str


class SubmitRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    answers: list[SubmitAnswerItem]


class AnswerResult(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    question_id: int = Field(serialization_alias="questionId")
    question_no: int = Field(serialization_alias="questionNo")
    user_answer: str = Field(serialization_alias="userAnswer")
    correct_answer: str = Field(serialization_alias="correctAnswer")
    is_correct: bool = Field(serialization_alias="isCorrect")


class SubmitResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    total: int
    correct: int
    accuracy: float
    results: list[AnswerResult]


class WrongQuestionResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    question_id: int = Field(serialization_alias="questionId")
    question_no: int = Field(serialization_alias="questionNo")
    question_type: str | None = Field(serialization_alias="questionType")
    pdf_file: str | None = Field(serialization_alias="pdfFile")
    page_no: int | None = Field(serialization_alias="pageNo")
    wrong_count: int = Field(serialization_alias="wrongCount")
    status: str
