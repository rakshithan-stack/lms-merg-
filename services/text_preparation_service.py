"""Text cleaning and preparation utilities for AI consumption."""

from __future__ import annotations

import re


class TextPreparationService:
    """Cleans open-ended feedback and formats it for downstream AI analysis."""

    _MIN_WORDS = 3
    _MAX_CHARS_PER_BATCH = 6000
    _SPECIAL_CHARS_PATTERN = re.compile(r"[^a-z0-9\s.,!?\-']+")
    _MULTISPACE_PATTERN = re.compile(r"\s+")

    def clean_responses(self, responses: list[str | None]) -> list[str]:
        """Normalize responses and remove low-signal entries."""
        seen: set[str] = set()
        cleaned: list[str] = []

        for response in responses:
            if response is None:
                continue

            normalized = response.strip().lower()
            normalized = self._SPECIAL_CHARS_PATTERN.sub(" ", normalized)
            normalized = self._MULTISPACE_PATTERN.sub(" ", normalized).strip()

            if not normalized:
                continue

            if len(normalized.split()) < self._MIN_WORDS:
                continue

            if normalized in seen:
                continue

            seen.add(normalized)
            cleaned.append(normalized)

        return cleaned

    def format_for_ai(self, cleaned_responses: list[str]) -> str | list[str]:
        """Format responses for prompt input and split batches over size limit."""
        header = "Feedback Responses:\n"
        if not cleaned_responses:
            return header

        batches: list[str] = []
        current_lines: list[str] = []

        for response in cleaned_responses:
            proposed_lines = current_lines + [response]
            candidate = header + "\n".join(proposed_lines)

            if len(candidate) <= self._MAX_CHARS_PER_BATCH:
                current_lines = proposed_lines
                continue

            if current_lines:
                batches.append(header + "\n".join(current_lines))
                current_lines = [response]
            else:
                batches.append(header + response[: self._MAX_CHARS_PER_BATCH - len(header)])
                current_lines = []

        if current_lines:
            batches.append(header + "\n".join(current_lines))

        return batches[0] if len(batches) == 1 else batches
