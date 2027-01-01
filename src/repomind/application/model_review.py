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


def _validate_minimum_agreement(minimum_agreement: int) -> None:
    if type(minimum_agreement) is not int or minimum_agreement < 1:
        raise ValueError("minimum_agreement must be a positive integer.")


def _reviewer_identity(provider: str, model: str) -> tuple[str, str]:
    if not isinstance(provider, str) or not isinstance(model, str):
        raise ValueError("Every model reviewer must identify its provider and model.")
    identity = (provider.strip().casefold(), model.strip().casefold())
    if not all(identity):
        raise ValueError("Every model reviewer must identify its provider and model.")
    return identity


def _finding_identity(finding: ReviewFinding) -> tuple[str, str, str] | None:
    key = (
        finding.rule_id.strip().upper(),
        finding.file_path.strip().replace("\\", "/"),
        " ".join(finding.message.split()).casefold(),
    )
    return key if all(key) else None


def _collect_consensus_findings(
    opinions: tuple[ModelOpinion, ...], reviewer_count: int,
) -> tuple[ConsensusFinding, ...]:
    counts: Counter[tuple[str, str, str]] = Counter()
    representatives: dict[tuple[str, str, str], ReviewFinding] = {}
    for opinion in opinions:
        seen_by_reviewer: set[tuple[str, str, str]] = set()
        for finding in opinion.findings:
            key = _finding_identity(finding)
            if key is None or key in seen_by_reviewer:
                continue
            seen_by_reviewer.add(key)
            counts[key] += 1
            representatives.setdefault(key, finding)
    return tuple(
        ConsensusFinding(representatives[key], count, reviewer_count)
        for key, count in sorted(counts.items())
    )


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
    _validate_minimum_agreement(minimum_agreement)
    unique_opinions: dict[tuple[str, str], ModelOpinion] = {}
    for opinion in opinions:
        identity = _reviewer_identity(opinion.provider, opinion.model)
        if identity in unique_opinions:
            raise ValueError(f"Duplicate reviewer result: {opinion.provider}/{opinion.model}.")
        unique_opinions[identity] = opinion

    opinion_values = tuple(unique_opinions.values())
    reviewer_count = len(opinion_values)
    findings = tuple(
        item for item in _collect_consensus_findings(opinion_values, reviewer_count)
        if item.agreement_count >= minimum_agreement
    )
    return ReviewConsensus(opinion_values, findings, reviewer_count)


def review_with_models(
    reviewers: list[tuple[ModelReviewer, str]],
    prompt: str,
    *,
    minimum_agreement: int = 2,
) -> ReviewConsensus:
    """Run configured reviewers and combine their independent opinions.

    Validate reviewer identities and the agreement threshold before invoking any
    adapter, so invalid configuration cannot trigger unnecessary external calls.
    """
    _validate_minimum_agreement(minimum_agreement)
    if not prompt.strip():
        raise ValueError("Review prompt must not be empty.")
    if not reviewers:
        raise ValueError("At least one model reviewer must be configured.")

    configured: set[tuple[str, str]] = set()
    for reviewer, role in reviewers:
        identity = _reviewer_identity(reviewer.provider, reviewer.model)
        if identity in configured:
            raise ValueError(f"Duplicate configured reviewer: {reviewer.provider}/{reviewer.model}.")
        if not isinstance(role, str) or not role.strip():
            raise ValueError("Every model reviewer must have a non-empty role.")
        configured.add(identity)

    opinions: list[ModelOpinion] = []
    for reviewer, role in reviewers:
        opinion = reviewer.review(prompt, role=role)
        if _reviewer_identity(opinion.provider, opinion.model) != _reviewer_identity(
            reviewer.provider, reviewer.model,
        ):
            raise ValueError("Reviewer result identity does not match its configured adapter.")
        opinions.append(opinion)
    return build_consensus(opinions, minimum_agreement=minimum_agreement)
