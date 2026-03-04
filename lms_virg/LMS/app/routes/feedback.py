import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import create_feedback_summary, get_latest_feedback_summary
from app.database import get_db
from app.schemas import FeedbackSummaryCreate, FeedbackSummaryResponse, FeedbackSummarySaveResponse
from app.services.summary_service import extract_text_from_pdf, generate_summary_from_text


logger = logging.getLogger(__name__)
router = APIRouter(tags=["feedback"])


@router.post(
    "/save-summary",
    response_model=FeedbackSummarySaveResponse,
    status_code=status.HTTP_201_CREATED,
)
async def save_summary(
    course_id: str = Form(..., min_length=1, max_length=100),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> FeedbackSummarySaveResponse:
    payload = await _create_summary_payload(course_id=course_id, file=file)

    try:
        record = await create_feedback_summary(db, payload)
    except SQLAlchemyError as exc:
        await db.rollback()
        logger.exception("Database error while saving summary", extra={"course_id": payload.course_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while saving summary.",
        ) from exc

    return FeedbackSummarySaveResponse(
        message="Summary saved successfully.",
        data=FeedbackSummaryResponse.model_validate(record),
    )


@router.get(
    "/get-summary/{course_id}",
    response_model=FeedbackSummaryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_summary(
    course_id: str,
    db: AsyncSession = Depends(get_db),
) -> FeedbackSummaryResponse:
    normalized_course_id = course_id.strip()
    if not normalized_course_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="course_id cannot be blank.",
        )

    try:
        record = await get_latest_feedback_summary(db, normalized_course_id)
    except SQLAlchemyError as exc:
        logger.exception("Database error while reading summary", extra={"course_id": normalized_course_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while reading summary.",
        ) from exc

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No summary found for course_id={normalized_course_id}",
        )

    return FeedbackSummaryResponse.model_validate(record)


@router.post(
    "/regenerate-summary",
    response_model=FeedbackSummarySaveResponse,
    status_code=status.HTTP_201_CREATED,
)
async def regenerate_summary(
    course_id: str = Form(..., min_length=1, max_length=100),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> FeedbackSummarySaveResponse:
    payload = await _create_summary_payload(course_id=course_id, file=file)

    try:
        record = await create_feedback_summary(db, payload)
    except SQLAlchemyError as exc:
        await db.rollback()
        logger.exception("Database error while regenerating summary", extra={"course_id": payload.course_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while regenerating summary.",
        ) from exc

    return FeedbackSummarySaveResponse(
        message="Summary regenerated successfully.",
        data=FeedbackSummaryResponse.model_validate(record),
    )


async def _create_summary_payload(course_id: str, file: UploadFile) -> FeedbackSummaryCreate:
    normalized_course_id = course_id.strip()
    if not normalized_course_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="course_id cannot be blank.",
        )

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a valid PDF file.",
        )

    try:
        pdf_bytes = await file.read()
        text = extract_text_from_pdf(pdf_bytes)
        summary = generate_summary_from_text(course_id=normalized_course_id, text=text)
        return FeedbackSummaryCreate(**summary.model_dump(exclude={"id", "created_at"}))
    except ValueError as exc:
        logger.exception(
            "Invalid PDF content for summary generation",
            extra={"course_id": normalized_course_id},
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception(
            "Unexpected error while generating summary from uploaded PDF",
            extra={"course_id": normalized_course_id},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate summary from uploaded PDF.",
        ) from exc
    finally:
        await file.close()
