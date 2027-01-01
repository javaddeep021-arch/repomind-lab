from __future__ import annotations

from repomind.domain.models import AnalysisResult


def calculate_health_score(result: AnalysisResult) -> int:
    """Calculate a simple 0–100 score from reported finding severities.

    Each error deducts 10 points, each warning 5, and each info finding 1.
    The score is a triage indicator, not a substitute for code review.
    """
    deductions = {"error": 10, "warning": 5, "info": 1}
    penalty = sum(deductions.get(item.severity.lower(), 0) for item in result.findings)
    return max(0, 100 - penalty)


def health_label(score: int) -> str:
    """Return a human-readable label for a bounded health score."""
    if not 0 <= score <= 100:
        raise ValueError("Health score must be between 0 and 100.")
    if score >= 90:
        return "excellent"
    if score >= 75:
        return "good"
    if score >= 50:
        return "needs attention"
    return "critical"
