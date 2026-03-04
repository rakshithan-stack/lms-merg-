"""Deterministic aggregation and statistics utilities for feedback analytics."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any


class AggregationService:
    """Computes quantitative metrics from structured feedback payloads."""

    VALID_RATINGS = (1, 2, 3, 4, 5)

    def calculate_rating_metrics(self, ratings: list[int]) -> dict[str, Any]:
        """Calculate rating totals, average, distribution, and percentages."""
        distribution: dict[str, int] = {str(value): 0 for value in self.VALID_RATINGS}
        filtered_ratings = [rating for rating in ratings if rating in self.VALID_RATINGS]

        for rating in filtered_ratings:
            distribution[str(rating)] += 1

        total_responses = len(filtered_ratings)
        average_rating = round(sum(filtered_ratings) / total_responses, 2) if total_responses else 0.0

        if total_responses:
            percentages = {
                key: round((count / total_responses) * 100, 2)
                for key, count in distribution.items()
            }
        else:
            percentages = {key: 0.0 for key in distribution}

        return {
            "total_responses": total_responses,
            "average_rating": average_rating,
            "rating_distribution": distribution,
            "rating_percentages": percentages,
        }

    def calculate_closed_answer_stats(self, closed_answers: list[dict[str, Any]]) -> dict[str, Any]:
        """Calculate per-question option frequencies, percentages, and top selections."""
        if not closed_answers:
            return {}

        grouped: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "type": "",
                "total_responses": 0,
                "option_counts": Counter(),
            }
        )

        for answer in closed_answers:
            question_id = str(answer.get("question_id", "")).strip()
            question_type = str(answer.get("type", "")).strip()

            if not question_id or question_type not in {"single_choice", "multiple_choice", "dropdown"}:
                continue

            entry = grouped[question_id]
            entry["type"] = question_type

            selected_option = answer.get("selected_option")
            options = self._normalize_selected_options(question_type, selected_option)
            if not options:
                continue

            entry["total_responses"] += 1
            for option in options:
                entry["option_counts"][option] += 1

        result: dict[str, Any] = {}
        for question_id, payload in grouped.items():
            total = payload["total_responses"]
            option_counts: Counter[str] = payload["option_counts"]
            if total == 0:
                option_stats: dict[str, dict[str, float | int]] = {}
                most_selected: str | list[str] | None = None
            else:
                option_stats = {
                    option: {
                        "frequency": count,
                        "percentage": round((count / total) * 100, 2),
                    }
                    for option, count in sorted(option_counts.items())
                }
                max_count = max(option_counts.values(), default=0)
                tied_options = sorted(
                    option for option, count in option_counts.items() if count == max_count
                )
                most_selected = tied_options if len(tied_options) > 1 else tied_options[0]

            result[question_id] = {
                "type": payload["type"],
                "total_responses": total,
                "option_stats": option_stats,
                "most_selected_option": most_selected,
            }

        return result

    def validate_threshold(self, total_responses: int) -> dict[str, str] | None:
        """Return insufficient-data marker if the sample size is below threshold."""
        if total_responses < 5:
            return {"status": "insufficient_data"}
        return None

    @staticmethod
    def _normalize_selected_options(question_type: str, selected_option: Any) -> list[str]:
        if question_type in {"single_choice", "dropdown"}:
            if not isinstance(selected_option, str):
                return []
            normalized = selected_option.strip()
            return [normalized] if normalized else []

        if question_type == "multiple_choice":
            if isinstance(selected_option, list):
                candidates = selected_option
            elif isinstance(selected_option, str):
                candidates = [part.strip() for part in selected_option.split(",")]
            else:
                return []

            return [str(item).strip() for item in candidates if str(item).strip()]

        return []
