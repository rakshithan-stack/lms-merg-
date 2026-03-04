import io
import re
from collections import Counter
from datetime import datetime, timezone
from uuid import uuid4

from pypdf import PdfReader

from app.schemas import FeedbackSummaryResponse


POSITIVE_WORDS = {
    "clear",
    "helpful",
    "engaging",
    "excellent",
    "good",
    "great",
    "supportive",
    "practical",
    "interactive",
    "organized",
}

NEGATIVE_WORDS = {
    "confusing",
    "poor",
    "difficult",
    "slow",
    "unclear",
    "boring",
    "limited",
    "lack",
    "issue",
    "problem",
    "improve",
}

THEME_KEYWORDS = {
    "Teaching quality": {"teaching", "instructor", "faculty", "explain", "delivery"},
    "Practical learning": {"lab", "hands-on", "practical", "project", "exercise"},
    "Course pace": {"pace", "fast", "slow", "timing", "duration"},
    "Assessment": {"exam", "quiz", "assignment", "evaluation", "grading"},
    "Course material": {"content", "material", "notes", "slides", "resources"},
}

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "was",
    "were",
    "with",
}


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    if not pdf_bytes:
        raise ValueError("Uploaded PDF file is empty.")

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        extracted = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:  # noqa: BLE001 - library raises heterogeneous parse exceptions
        raise ValueError("Unable to read the uploaded PDF file.") from exc

    text = " ".join(part.strip() for part in extracted if part and part.strip())
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        raise ValueError("No readable text found in the uploaded PDF.")

    return text


def generate_summary_from_text(course_id: str, text: str) -> FeedbackSummaryResponse:
    normalized = re.sub(r"\s+", " ", text).strip()
    sentences = _split_sentences(normalized)
    total_responses = _estimate_total_responses(text)
    average_rating = _estimate_average_rating(normalized)
    sentiment = _detect_sentiment(normalized)
    executive_summary = _build_executive_summary(sentences, normalized)
    strengths = _extract_strengths(sentences)
    improvements = _extract_improvements(sentences)
    themes = _extract_themes(normalized)

    return FeedbackSummaryResponse(
        id=uuid4(),
        course_id=course_id,
        total_responses=total_responses,
        average_rating=average_rating,
        sentiment=sentiment,
        executive_summary=executive_summary,
        strengths=strengths,
        improvements=improvements,
        themes=themes,
        model_version="local-heuristic-v1",
        created_at=datetime.now(timezone.utc),
    )


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [item.strip() for item in parts if item and len(item.strip()) > 20]


def _estimate_total_responses(text: str) -> int:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    detailed_lines = [line for line in lines if len(line.split()) >= 3]
    if detailed_lines:
        return len(detailed_lines)
    return max(1, len(_split_sentences(text)))


def _estimate_average_rating(text: str) -> float:
    rating_values: list[float] = []
    for match in re.finditer(r"(?i)(?:rating|score)\s*[:\-]?\s*([0-5](?:\.\d+)?)", text):
        rating_values.append(float(match.group(1)))

    for match in re.finditer(r"([0-5](?:\.\d+)?)\s*/\s*5", text):
        rating_values.append(float(match.group(1)))

    if not rating_values:
        return 0.0

    return round(sum(rating_values) / len(rating_values), 2)


def _detect_sentiment(text: str) -> str:
    words = re.findall(r"[a-zA-Z']+", text.lower())
    positive = sum(1 for word in words if word in POSITIVE_WORDS)
    negative = sum(1 for word in words if word in NEGATIVE_WORDS)
    score = positive - negative

    if score > 1:
        return "Positive"
    if score < -1:
        return "Negative"
    return "Neutral"


def _build_executive_summary(sentences: list[str], fallback_text: str) -> str:
    if sentences:
        summary = " ".join(sentences[:3]).strip()
    else:
        summary = fallback_text[:600].strip()

    if len(summary) > 600:
        summary = f"{summary[:597].rstrip()}..."
    return summary or "Summary generated from uploaded feedback document."


def _extract_strengths(sentences: list[str]) -> list[str]:
    candidates = [
        sentence
        for sentence in sentences
        if _keyword_score(sentence, POSITIVE_WORDS) > _keyword_score(sentence, NEGATIVE_WORDS)
    ]
    cleaned = _deduplicate(candidates, limit=3)
    if cleaned:
        return cleaned
    return ["Feedback contains positive remarks, but explicit strengths were limited."]


def _extract_improvements(sentences: list[str]) -> list[str]:
    candidates = [
        sentence
        for sentence in sentences
        if _keyword_score(sentence, NEGATIVE_WORDS) > _keyword_score(sentence, POSITIVE_WORDS)
    ]
    cleaned = _deduplicate(candidates, limit=3)
    if cleaned:
        return cleaned
    return ["No direct improvement requests were clearly identified in the feedback text."]


def _extract_themes(text: str) -> list[str]:
    lowered = text.lower()
    ranked: list[tuple[str, int]] = []
    for theme, keywords in THEME_KEYWORDS.items():
        score = sum(lowered.count(keyword) for keyword in keywords)
        if score > 0:
            ranked.append((theme, score))

    if ranked:
        ranked.sort(key=lambda item: item[1], reverse=True)
        return [name for name, _ in ranked[:3]]

    words = re.findall(r"[a-zA-Z']+", lowered)
    common = Counter(word for word in words if len(word) > 3 and word not in STOPWORDS).most_common(3)
    if common:
        return [word.title() for word, _ in common]

    return ["General course experience"]


def _keyword_score(text: str, keywords: set[str]) -> int:
    lowered = text.lower()
    return sum(1 for keyword in keywords if keyword in lowered)


def _deduplicate(values: list[str], limit: int) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in values:
        normalized = re.sub(r"\s+", " ", item).strip()
        if not normalized:
            continue
        key = normalized.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(normalized)
        if len(result) >= limit:
            break
    return result
