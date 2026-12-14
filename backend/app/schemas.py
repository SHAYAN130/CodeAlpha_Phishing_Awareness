from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator
Username = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_.-]+$")]
Password = Annotated[str, StringConstraints(min_length=12, max_length=128)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]


class RegisterRequest(BaseModel):
    username: Username
    email: EmailStr
    password: Password


class LoginRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: Annotated[str, StringConstraints(min_length=32, max_length=256)]
    new_password: Password


class PasswordChangeRequest(BaseModel):
    current_password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    new_password: Password


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime


class UserUpdate(BaseModel):
    username: Username | None = None
    email: EmailStr | None = None


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    display_name: str | None
    organization: str | None


class ProfileUpdate(BaseModel):
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] | None = None
    organization: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None = None


class CategoryRead(BaseModel):
    id: int
    slug: str
    name: str


class CategoryCreate(BaseModel):
    slug: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=64, pattern=r"^[a-z0-9-]+$")]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]


class LessonRead(BaseModel):
    id: int
    category_id: int
    category: str
    slug: str
    title: str
    summary: str
    content: str | None = None
    difficulty: str
    estimated_minutes: int
    completed: bool = False


class LessonCreate(BaseModel):
    category_id: int
    slug: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")]
    title: ShortText
    summary: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    content: Annotated[str, StringConstraints(min_length=1, max_length=50000)]
    difficulty: Annotated[str, StringConstraints(pattern=r"^(beginner|intermediate|advanced)$")]
    estimated_minutes: int = Field(default=5, ge=1, le=240)
    is_published: bool = False


class QuizCreate(BaseModel):
    slug: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")]
    title: ShortText
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    difficulty: Annotated[str, StringConstraints(pattern=r"^(beginner|intermediate|advanced)$")]
    pass_percent: int = Field(default=70, ge=1, le=100)
    is_published: bool = False


class QuizOptionCreate(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    is_correct: bool = False


class QuizQuestionCreate(BaseModel):
    quiz_id: int
    prompt: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    explanation: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    position: int = Field(ge=0, le=1000)
    options: list[QuizOptionCreate] = Field(min_length=2, max_length=10)

    @model_validator(mode="after")
    def require_single_correct_option(self) -> "QuizQuestionCreate":
        if sum(option.is_correct for option in self.options) != 1:
            raise ValueError("Exactly one quiz option must be marked correct.")
        return self


class QuizQuestionUpdate(BaseModel):
    prompt: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)] | None = None
    explanation: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)] | None = None
    position: int | None = Field(default=None, ge=0, le=1000)
    options: list[QuizOptionCreate] | None = Field(default=None, min_length=2, max_length=10)

    @model_validator(mode="after")
    def require_single_correct_option_when_replacing_options(self) -> "QuizQuestionUpdate":
        if self.options is not None and sum(option.is_correct for option in self.options) != 1:
            raise ValueError("Exactly one quiz option must be marked correct.")
        return self


class QuizRead(BaseModel):
    id: int
    slug: str
    title: str
    description: str
    difficulty: str
    pass_percent: int
    question_count: int


class QuizOptionRead(BaseModel):
    id: int
    text: str
    position: int


class QuizQuestionRead(BaseModel):
    id: int
    prompt: str
    position: int
    options: list[QuizOptionRead]


class QuizAnswerInput(BaseModel):
    question_id: int
    option_id: int


class QuizSubmission(BaseModel):
    answers: list[QuizAnswerInput] = Field(min_length=1, max_length=100)


class QuizAnswerFeedback(BaseModel):
    question_id: int
    selected_option_id: int
    correct_option_id: int
    correct: bool
    explanation: str


class QuizSubmissionResult(BaseModel):
    attempt_id: str
    score: int
    total_questions: int
    percent: int
    passed: bool
    answers: list[QuizAnswerFeedback]


class ScenarioOption(BaseModel):
    id: int
    text: str


class ScenarioRead(BaseModel):
    id: int
    slug: str
    title: str
    category: str
    scenario_text: str
    options: list[ScenarioOption]


class ScenarioSubmit(BaseModel):
    option_id: int = Field(ge=0, le=20)


class ScenarioFeedback(BaseModel):
    attempt_id: str
    correct: bool
    explanation: str


class AchievementRead(BaseModel):
    id: int
    slug: str
    name: str
    description: str
    earned: bool = False
    awarded_at: datetime | None = None


class CertificateRead(BaseModel):
    id: str
    verification_id: str
    course_name: str
    issued_at: datetime


class ActivityRead(BaseModel):
    event_type: str
    details: dict[str, Any]
    created_at: datetime


class AdminUserUpdate(BaseModel):
    is_active: bool | None = None
    role: Annotated[str, StringConstraints(pattern=r"^(learner|admin)$")] | None = None


class EmailAnalysisRequest(BaseModel):
    sender: Annotated[str, StringConstraints(strip_whitespace=True, max_length=320)] = ""
    subject: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50000)]


class EmailAnalysisResponse(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    classification: Annotated[str, StringConstraints(pattern=r"^(legitimate|suspicious|phishing)$")]
    warning_signs: list[str]
    explanation: str
    recommended_actions: list[str]
    analysis_source: Annotated[str, StringConstraints(pattern=r"^(local-rule-engine|configured-ai-provider)$")]


class AssistantRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class AssistantResponse(BaseModel):
    answer: str
    topics: list[str]
    response_source: Annotated[str, StringConstraints(pattern=r"^(local-safe-fallback|configured-ai-provider)$")]
