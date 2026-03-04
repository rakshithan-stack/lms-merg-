from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FeedbackSummaryCreate(BaseModel):
    course_id: str = Field(..., min_length=1, max_length=100)
    total_responses: int = Field(..., ge=0)
    average_rating: float = Field(..., ge=0.0, le=5.0)
    sentiment: str = Field(..., min_length=1, max_length=50)
    executive_summary: str = Field(..., min_length=1)
    strengths: list[str] = Field(..., min_length=1)
    improvements: list[str] = Field(..., min_length=1)
    themes: list[str] = Field(..., min_length=1)
    model_version: str = Field(..., min_length=1, max_length=50)


class FeedbackSummaryResponse(FeedbackSummaryCreate):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FeedbackSummarySaveResponse(BaseModel):
    message: str
    data: FeedbackSummaryResponse
