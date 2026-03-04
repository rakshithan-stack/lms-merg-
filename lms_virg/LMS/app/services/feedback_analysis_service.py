"""Orchestration layer for complete feedback analysis pipeline."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from app.services.aggregation_service import AggregationService
from app.services.ai_insight_service import AIInsightService
from app.services.text_preparation_service import TextPreparationService


class FeedbackAnalysisService:
    """Coordinates deterministic analytics, text prep, and AI insight generation."""

    def __init__(
        self,
        aggregation_service: AggregationService | None = None,
        text_preparation_service: TextPreparationService | None = None,
        ai_insight_service: AIInsightService | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self.aggregation_service = aggregation_service or AggregationService()
        self.text_preparation_service = text_preparation_service or TextPreparationService()
        self.ai_insight_service = ai_insight_service or AIInsightService()
        self.logger = logger or logging.getLogger(__name__)

    def analyze_feedback(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Run full analysis workflow and return combined structured result."""
        course_id = payload.get("course_id")
        ratings = payload.get("ratings", [])
        closed_answers = payload.get("closed_answers", [])

        rating_metrics = self.aggregation_service.calculate_rating_metrics(ratings)
        closed_answer_stats = self.aggregation_service.calculate_closed_answer_stats(closed_answers)

        quantitative_metrics = {
            **rating_metrics,
            "closed_answer_stats": closed_answer_stats,
        }

        threshold_result = self.aggregation_service.validate_threshold(rating_metrics["total_responses"])
        if threshold_result:
            self.logger.info("Threshold not met; AI insights skipped", extra={"course_id": course_id})
            return {
                "course_id": course_id,
                "quantitative_metrics": quantitative_metrics,
                "qualitative_insights": threshold_result,
            }

        raw_feedback = payload.get("open_feedback") or payload.get("responses") or payload.get("open_answers") or []
        cleaned_feedback = self.text_preparation_service.clean_responses(raw_feedback)
        formatted_feedback = self.text_preparation_service.format_for_ai(cleaned_feedback)

        qualitative_insights = self._generate_qualitative_insights(formatted_feedback, rating_metrics)

        return {
            "course_id": course_id,
            "quantitative_metrics": quantitative_metrics,
            "qualitative_insights": qualitative_insights,
        }

    def _generate_qualitative_insights(
        self,
        formatted_feedback: str | list[str],
        rating_metrics: dict[str, Any],
    ) -> dict[str, Any]:
        if isinstance(formatted_feedback, str):
            return self.ai_insight_service.generate_insights(formatted_feedback, rating_metrics)

        batch_outputs = [
            self.ai_insight_service.generate_insights(batch, rating_metrics)
            for batch in formatted_feedback
        ]

        merged_insights = self._merge_batch_insights([item["insights"] for item in batch_outputs])

        return {
            "insights": merged_insights,
            "model_version": batch_outputs[0]["model_version"] if batch_outputs else "",
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def _merge_batch_insights(batch_insights: list[dict[str, Any]]) -> dict[str, Any]:
        if not batch_insights:
            return {
                "executive_summary": "",
                "overall_sentiment": "Neutral",
                "strengths": [],
                "improvement_areas": [],
                "recurring_themes": [],
            }

        summaries = [item.get("executive_summary", "") for item in batch_insights if item.get("executive_summary")]
        sentiments = [item.get("overall_sentiment") for item in batch_insights if item.get("overall_sentiment")]
        strengths = FeedbackAnalysisService._unique_preserve_order(
            text for item in batch_insights for text in item.get("strengths", [])
        )
        improvements = FeedbackAnalysisService._unique_preserve_order(
            text for item in batch_insights for text in item.get("improvement_areas", [])
        )
        themes = FeedbackAnalysisService._unique_preserve_order(
            text for item in batch_insights for text in item.get("recurring_themes", [])
        )

        overall_sentiment = sentiments[0] if sentiments and all(sent == sentiments[0] for sent in sentiments) else "Mixed"

        return {
            "executive_summary": " ".join(summaries).strip(),
            "overall_sentiment": overall_sentiment,
            "strengths": strengths,
            "improvement_areas": improvements,
            "recurring_themes": themes,
        }

    @staticmethod
    def _unique_preserve_order(values: Any) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for value in values:
            if not isinstance(value, str):
                continue
            if value in seen:
                continue
            seen.add(value)
            result.append(value)
        return result
