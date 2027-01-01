from __future__ import annotations

from repomind.domain.models import Finding, FunctionComplexity


def check_complexity(complexity: list[FunctionComplexity]) -> list[Finding]:
    """Report functions whose measured cyclomatic complexity is high."""
    findings: list[Finding] = []
    for function in complexity:
        if function.score > 20:
            severity = "error"
            level = "very high"
        elif function.score > 10:
            severity = "warning"
            level = "high"
        else:
            continue

        findings.append(Finding(
            rule_id="COMPLEXITY001",
            message=(
                f"Function '{function.name}' has {level} cyclomatic complexity "
                f"(score {function.score}); consider splitting it into smaller functions."
            ),
            file_path=function.file_path,
            line=function.line,
            severity=severity,
        ))
    return findings
