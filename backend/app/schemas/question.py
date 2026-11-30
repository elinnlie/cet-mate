from pydantic import BaseModel, ConfigDict, Field


class OptionResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    label: str = Field(serialization_alias="label")
    content: str = Field(serialization_alias="content")

    @classmethod
    def build(cls, option):
        return cls(label=option.option_label, content=option.option_content)


class QuestionResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    id: int
    question_no: int = Field(serialization_alias="questionNo")
    exam_type: str = Field(serialization_alias="examType")
    year: int | None
    question_type: str | None = Field(serialization_alias="questionType")
    pdf_file: str | None = Field(serialization_alias="pdfFile")
    page_no: int | None = Field(serialization_alias="pageNo")
    content: str | None = None
    material_id: int | None = Field(default=None, serialization_alias="materialId")
    options: list[OptionResponse] = Field(default_factory=list)


class QuestionListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    questions: list[QuestionResponse]
    total: int


class MaterialResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    id: int
    kind: str
    title: str
    content: str
    translation: str | None = None


class TranslationResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    material_id: int = Field(serialization_alias="materialId")
    translation: str
    source: str


class PaperResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    id: int
    exam_type: str = Field(serialization_alias="examType")
    year: int
    month: int
    set_no: int = Field(serialization_alias="setNo")
    title: str
    source_pdf: str | None = Field(serialization_alias="sourcePdf")
    answer_pdf: str | None = Field(serialization_alias="answerPdf")
    total_questions: int = Field(serialization_alias="totalQuestions")
    materials: list[MaterialResponse] = Field(default_factory=list)


class QuestionContextResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    questionId: int
    questionNo: int | None = None
    questionType: str | None = None
    year: int | None = None
    pdfFile: str | None = None
    pageNo: int | None = None
    paperId: int | None = None
    content: str | None = None
    options: list[OptionResponse] = Field(default_factory=list)
    answer: str | None = None
    hasExplanation: bool = False
    userAnswer: str | None = None
    isCorrect: bool | None = None
    answeredAt: int | None = None


class ExplanationResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    question_id: int = Field(serialization_alias="questionId")
    explanation: str
    source: str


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
    content: str | None = None
    pdf_file: str | None = Field(serialization_alias="pdfFile")
    page_no: int | None = Field(serialization_alias="pageNo")
    wrong_count: int = Field(serialization_alias="wrongCount")
    status: str
