"""AI-based qualitative insight generation using Anthropic Claude."""

from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timezone
from typing import Any

from anthropic import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    Anthropic,
    RateLimitError,
)


class AIInsightServiceError(Exception):
    """Base exception for AI insight service failures."""


class AIResponseValidationError(AIInsightServiceError):
    """Raised when the model returns malformed or invalid JSON."""


class AIInsightService:
    """Generates structured qualitative insights from formatted feedback."""

    SENTIMENTS = {"Positive", "Neutral", "Negative", "Mixed"}

    def __init__(
        self,
        model: str = "claude-3-5-sonnet-latest",
        max_retries: int = 3,
        timeout_seconds: float = 30.0,
        logger: logging.Logger | None = None,
        client: Anthropic | None = None,
    ) -> None:
        self.model = model
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds
        self.logger = logger or logging.getLogger(__name__)
        self.client = client or self._build_client()

    def generate_insights(self, feedback_text: str, rating_metrics: dict[str, Any]) -> dict[str, Any]:
        """Call Claude and return validated insight JSON with metadata."""
        prompt = self._build_prompt(feedback_text, rating_metrics)

        self.logger.info("Generating AI insights", extra={"model_version": self.model})

        response_text = self._call_with_retry(prompt)
        insights = self._validate_and_parse_response(response_text)

        return {
            "insights": insights,
            "model_version": self.model,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    def _build_client(self) -> Anthropic:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise AIInsightServiceError("ANTHROPIC_API_KEY environment variable is not set")
        return Anthropic(api_key=api_key, timeout=self.timeout_seconds)

    def _call_with_retry(self, prompt: str) -> str:
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=1200,
                    temperature=0,
                    messages=[{"role": "user", "content": prompt}],
                )

                text_parts = [block.text for block in response.content if getattr(block, "type", "") == "text"]
                response_text = "\n".join(part.strip() for part in text_parts if part.strip())
                if not response_text:
                    raise AIResponseValidationError("Model returned empty content")
                return response_text
            except (APITimeoutError, APIConnectionError, RateLimitError, APIStatusError) as exc:
                last_error = exc
                self.logger.warning(
                    "AI request failed, retrying",
                    extra={"attempt": attempt, "max_retries": self.max_retries, "error": str(exc)},
                )
                if attempt == self.max_retries:
                    break
                time.sleep(min(2 ** (attempt - 1), 4))

        raise AIInsightServiceError(f"AI request failed after retries: {last_error}")

    def _build_prompt(self, feedback_text: str, rating_metrics: dict[str, Any]) -> str:
        average_rating = rating_metrics.get("average_rating", 0.0)
        total_responses = rating_metrics.get("total_responses", 0)

        return (
            "You are a strict JSON generator for education feedback analytics. "
            "Return ONLY valid JSON and nothing else.\n\n"
            "Output schema (must match exactly):\n"
            "{\n"
            '  "executive_summary": "",\n'
            '  "overall_sentiment": "",\n'
            '  "strengths": [],\n'
            '  "improvement_areas": [],\n'
            '  "recurring_themes": []\n'
            "}\n\n"
            "Rules:\n"
            "1) No markdown, no code fences, no extra keys, no extra text.\n"
            "2) executive_summary: 5-8 lines, maximum 150 words.\n"
            "3) overall_sentiment must be exactly one of: Positive, Neutral, Negative, Mixed.\n"
            "4) strengths must contain 3-5 concise bullet-style insights as strings.\n"
            "5) improvement_areas must contain 3-5 concise bullet-style insights as strings.\n"
            "6) recurring_themes must contain keywords or short phrases as strings.\n"
            "7) Use the rating metrics explicitly for sentiment reasoning.\n\n"
            f"Rating Metrics:\n- average_rating: {average_rating}\n- total_responses: {total_responses}\n\n"
            f"Feedback Input:\n{feedback_text}\n"
        )

    def _validate_and_parse_response(self, response_text: str) -> dict[str, Any]:
        try:
            payload = json.loads(response_text)
        except json.JSONDecodeError as exc:
            raise AIResponseValidationError(f"Invalid JSON output from model: {exc}") from exc

        required_keys = {
            "executive_summary",
            "overall_sentiment",
            "strengths",
            "improvement_areas",
            "recurring_themes",
        }

        missing_keys = required_keys - payload.keys()
        extra_keys = payload.keys() - required_keys
        if missing_keys or extra_keys:
            raise AIResponseValidationError(
                f"JSON schema mismatch. Missing: {sorted(missing_keys)}, Extra: {sorted(extra_keys)}"
            )

        if payload["overall_sentiment"] not in self.SENTIMENTS:
            raise AIResponseValidationError("Invalid overall_sentiment value")

        for key in ("strengths", "improvement_areas", "recurring_themes"):
            if not isinstance(payload[key], list):
                raise AIResponseValidationError(f"{key} must be a list")
            if not all(isinstance(item, str) for item in payload[key]):
                raise AIResponseValidationError(f"{key} must contain only strings")

        if not isinstance(payload["executive_summary"], str):
            raise AIResponseValidationError("executive_summary must be a string")

        return payload
