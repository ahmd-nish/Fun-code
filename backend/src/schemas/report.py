import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from src.models.report import ReportStatus


class FeedbackItem(BaseModel):
    timestamp_offset_seconds: float = Field(description="Seconds since session start")
    observation: str
    suggestion: str


class EvaluationResult(BaseModel):
    overall_score: int = Field(ge=1, le=10)
    correctness_score: int = Field(ge=1, le=10)
    approach_score: int = Field(ge=1, le=10)
    time_management_score: int = Field(ge=1, le=10)
    specific_feedback: list[FeedbackItem] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    verdict: str = Field(description="One-sentence verdict on the candidate's performance")


class ReportResponse(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    status: ReportStatus
    content: dict | None = None
    generated_at: datetime | None = None

    model_config = {"from_attributes": True}


class ProblemSummary(BaseModel):
    id: uuid.UUID
    slug: str
    title: str
    difficulty: str

    model_config = {"from_attributes": True}


class ProblemDetail(BaseModel):
    id: uuid.UUID
    slug: str
    title: str
    description: str
    difficulty: str
    examples: list | None = None
    constraints: str | None = None
    starter_code: dict | None = None

    model_config = {"from_attributes": True}
