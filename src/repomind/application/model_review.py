from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, order=True)
class ReviewFinding:
    """A structured issue proposed by an independent model reviewer."""

    rule_id: str
    file_path: str
    message: str
    severity: str = "warning"


@dataclass(frozen=True)
class ModelOpinion:
    """One model's review result; model output is advisory, never authoritative."""

    provider: str
    model: str
    role: str
    summary: str
    findings: tuple[ReviewFinding, ...] = ()


class ModelReviewer(Protocol):
    """Adapter contract for a model that reviews an explicitly supplied prompt."""

    @property
    def provider(self) -> str: ...

    @property
    def model(self) -> str: ...

    def review(self, prompt: str, *, role: str) -> ModelOpinion: ...


@dataclass(frozen=True)
class ConsensusFinding:
    finding: ReviewFinding
    agreement_count: int
    reviewer_count: int


@dataclass(frozen=True)
class ReviewConsensus:
    opinions: tuple[ModelOpinion, ...]
    findings: tuple[ConsensusFinding, ...]
    reviewer_count: int


def build_consensus(
    opinions: list[ModelOpinion] | tuple[ModelOpinion, ...],
    *,
    minimum_agreement: int = 2,
) -> ReviewConsensus:
    """Keep findings independently raised by enough reviewers.

    Identity is the normalized rule, path, and message. Severity is deliberately
    excluded from identity so reviewers can agree on an issue while differing
    on its severity. This is a triage aid, not proof that a finding is correct.
    """
    if type(minimum_agreement) is not int or minimum_agreement < 1:
        raise ValueError("minimum_agreement must be a positive integer.")

    unique_opinions: dict[tuple[str, str], ModelOpinion] = {}
    for opinion in opinions:
        identity = (opinion.provider.strip().casefold(), opinion.model.strip().casefold())
        if not all(identity):
            raise ValueError("Every model opinion must identify its provider and model.")
        if identity in unique_opinions:
            raise ValueError(f"Duplicate reviewer result: {opinion.provider}/{opinion.model}.")
        unique_opinions[identity] = opinion

    reviewer_count = len(unique_opinions)
    counts: Counter[tuple[str, str, str]] = Counter()
    representatives: dict[tuple[str, str, str], ReviewFinding] = {}
    for opinion in unique_opinions.values():
        seen_by_reviewer: set[tuple[str, str, str]] = set()
        for finding in opinion.findings:
            key = (
                finding.rule_id.strip().upper(),
                finding.file_path.strip().replace("\\", "/"),
                " ".join(finding.message.split()).casefold(),
            )
            if not all(key):
                continue
            if key in seen_by_reviewer:
                continue
            seen_by_reviewer.add(key)
            counts[key] += 1
            representatives.setdefault(key, finding)

    consensus = tuple(
        ConsensusFinding(representatives[key], count, reviewer_count)
        for key, count in sorted(counts.items())
        if count >= minimum_agreement
    )
    return ReviewConsensus(tuple(unique_opinions.values()), consensus, reviewer_count)


def review_with_models(
    reviewers: list[tuple[ModelReviewer, str]],
    prompt: str,
    *,
    minimum_agreement: int = 2,
) -> ReviewConsensus:
    """Run configured reviewers and combine their independent opinions."""
    if not prompt.strip():
        raise ValueError("Review prompt must not be empty.")
    opinions = [reviewer.review(prompt, role=role) for reviewer, role in reviewers]
    return build_consensus(opinions, minimum_agreement=minimum_agreement)
