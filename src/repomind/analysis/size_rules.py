"""Rules for identifying source files that may have too many responsibilities."""

from __future__ import annotations

from repomind.domain.models import Finding, SourceFile
from repomind.domain.rules import Severity


def check_oversized_modules(
    files: list[SourceFile], warning_threshold_lines: int = 500,
) -> list[Finding]:
    """Flag source files at or above the configured physical-line threshold.

    File length is only a maintainability signal. Large generated files, data
    declarations, and cohesive modules may be legitimate exceptions.
    """
    if type(warning_threshold_lines) is not int or warning_threshold_lines < 1:
        raise ValueError("Module size warning threshold must be a positive integer.")

    return [
        Finding(
            rule_id="SIZE001",
            message=(
                f"Source file is large ({item.line_count} lines; threshold "
                f"{warning_threshold_lines}); review whether its responsibilities "
                "can be separated into cohesive modules."
            ),
            file_path=item.path.as_posix(),
            severity=Severity.WARNING,
        )
        for item in files
        if item.line_count >= warning_threshold_lines
    ]
