from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CourseFeedbackSummary
from app.schemas import FeedbackSummaryCreate


async def create_feedback_summary(
    db: AsyncSession,
    payload: FeedbackSummaryCreate,
) -> CourseFeedbackSummary:
    record = CourseFeedbackSummary(**payload.model_dump())
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


async def get_latest_feedback_summary(
    db: AsyncSession,
    course_id: str,
) -> CourseFeedbackSummary | None:
    stmt = (
        select(CourseFeedbackSummary)
        .where(CourseFeedbackSummary.course_id == course_id)
        .order_by(desc(CourseFeedbackSummary.created_at), desc(CourseFeedbackSummary.id))
        .limit(1)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
