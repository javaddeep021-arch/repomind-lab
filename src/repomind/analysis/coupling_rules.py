"""Rules for identifying modules with unusually high dependency coupling."""

from __future__ import annotations

from repomind.domain.models import Finding, ModuleMetrics
from repomind.domain.rules import Severity


def check_coupling_hotspots(
    metrics: list[ModuleMetrics], warning_threshold: int = 8,
) -> list[Finding]:
    """Flag modules whose combined unique fan-in and fan-out reaches a threshold.

    This is a review signal, not proof of poor design: highly reused modules can
    legitimately have high fan-in. Fan-in and fan-out remain visible separately.
    """
    if type(warning_threshold) is not int or warning_threshold < 1:
        raise ValueError("Coupling warning threshold must be a positive integer.")
    findings: list[Finding] = []
    for item in metrics:
        score = item.fan_in + item.fan_out
        if score >= warning_threshold:
            findings.append(Finding(
                rule_id="COUPLING001",
                message=(
                    f"Module has high dependency coupling (fan-in {item.fan_in} + "
                    f"fan-out {item.fan_out} = {score}; threshold {warning_threshold}); "
                    "review its responsibilities and dependency boundaries."
                ),
                file_path=item.file_path,
                severity=Severity.WARNING,
            ))
    return findings
