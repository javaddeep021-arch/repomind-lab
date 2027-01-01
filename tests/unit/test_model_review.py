import pytest

from repomind.application.model_review import (
    ModelOpinion,
    ReviewFinding,
    build_consensus,
    review_with_models,
)


def opinion(provider, model, findings=(), role="reviewer"):
    return ModelOpinion(provider, model, role, "review complete", tuple(findings))


def test_consensus_keeps_findings_reported_by_multiple_models():
    finding_a = ReviewFinding("SEC001", "src/app.py", "Validate input")
    finding_b = ReviewFinding("BUG001", "src/core.py", "Handle empty input")
    result = build_consensus([
        opinion("alpha", "one", [finding_a, finding_b]),
        opinion("beta", "two", [ReviewFinding("sec001", "src/app.py", "  Validate   input ")]),
        opinion("gamma", "three", []),
    ])

    assert result.reviewer_count == 3
    assert len(result.findings) == 1
    assert result.findings[0].finding == finding_a
    assert result.findings[0].agreement_count == 2
    assert result.findings[0].reviewer_count == 3


def test_one_reviewer_cannot_inflate_its_own_agreement():
    finding = ReviewFinding("BUG001", "a.py", "possible bug")
    result = build_consensus([opinion("alpha", "one", [finding, finding])])
    assert result.findings == ()


def test_duplicate_provider_model_is_rejected():
    with pytest.raises(ValueError, match="Duplicate reviewer"):
        build_consensus([opinion("Alpha", "one"), opinion("alpha", "ONE")])


@pytest.mark.parametrize("minimum", [0, -1, True, 1.5])
def test_invalid_minimum_agreement_is_rejected(minimum):
    with pytest.raises(ValueError, match="minimum_agreement"):
        build_consensus([], minimum_agreement=minimum)


def test_invalid_reviewer_identity_is_rejected():
    with pytest.raises(ValueError, match="identify"):
        build_consensus([opinion(" ", "model")])


def test_review_with_models_calls_each_reviewer_and_returns_consensus():
    class FakeReviewer:
        provider = "fake"
        model = "unit-test"

        def __init__(self, finding):
            self.finding = finding
            self.roles = []

        def review(self, prompt, *, role):
            assert prompt == "Review this patch"
            self.roles.append(role)
            return opinion(self.provider, self.model + role, [self.finding], role)

    finding = ReviewFinding("BUG001", "src/x.py", "Check boundary")
    first, second = FakeReviewer(finding), FakeReviewer(finding)
    result = review_with_models([(first, "architecture"), (second, "security")], "Review this patch")
    assert result.findings[0].agreement_count == 2
    assert first.roles == ["architecture"]
    assert second.roles == ["security"]


def test_empty_prompt_is_rejected_before_calling_reviewers():
    with pytest.raises(ValueError, match="prompt"):
        review_with_models([], "  ")


def test_empty_finding_identity_is_ignored():
    result = build_consensus([
        opinion("alpha", "one", [ReviewFinding("", "src/a.py", "missing rule")]),
        opinion("beta", "two", [ReviewFinding("", "src/a.py", "missing rule")]),
    ])
    assert result.findings == ()
