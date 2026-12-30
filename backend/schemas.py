from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.config import settings


class HealthResponse(BaseModel):
    status: Literal["ok"]


class SubjectResponse(BaseModel):
    id: str
    name: str
    description: str
    topics: list[str]


class StudentResponse(BaseModel):
    name: str
    program: str
    year: str
    avatar_initials: str
    study_streak_days: int


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)

    @field_validator("content")
    @classmethod
    def content_must_not_be_whitespace(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message content must not be empty.")
        return value


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messages: list[ChatMessage] = Field(
        min_length=1, max_length=settings.max_history_messages
    )

    @model_validator(mode="after")
    def latest_message_must_be_from_student(self) -> "ChatRequest":
        if self.messages[-1].role != "user":
            raise ValueError("The latest chat message must be from the student.")
        return self


class ChatResponse(BaseModel):
    answer: str


class TopicRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str = Field(min_length=1)

    @field_validator("topic")
    @classmethod
    def topic_must_not_be_whitespace(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Topic must not be empty.")
        return value


class NotesResponse(BaseModel):
    topic: str
    notes: str
    disclaimer: str


class QuizRequest(TopicRequest):
    question_count: int = Field(default=5, ge=1, le=5)


class QuizQuestion(BaseModel):
    question: str
    options: list[str] = Field(min_length=4, max_length=4)
    correct_answer: str
    explanation: str

    @model_validator(mode="after")
    def validate_answer(self) -> "QuizQuestion":
        if len(set(self.options)) != 4:
            raise ValueError("Quiz options must be distinct.")
        if self.correct_answer not in self.options:
            raise ValueError("The correct answer must match one of the options.")
        return self


class QuizResponse(BaseModel):
    topic: str
    questions: list[QuizQuestion] = Field(min_length=1, max_length=5)
    disclaimer: str
