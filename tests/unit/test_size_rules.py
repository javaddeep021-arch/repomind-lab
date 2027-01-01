from pathlib import Path
import pytest

from repomind.analysis.size_rules import check_oversized_modules
from repomind.domain.models import SourceFile


def test_flags_source_files_at_or_above_line_threshold():
    files = [
        SourceFile(Path("src/large.py"), "python", 501),
        SourceFile(Path("src/threshold.js"), "javascript", 500),
        SourceFile(Path("src/small.py"), "python", 499),
    ]
    findings = check_oversized_modules(files, warning_threshold_lines=500)
    assert [item.file_path for item in findings] == ["src/large.py", "src/threshold.js"]
    assert all(item.rule_id == "SIZE001" for item in findings)
    assert "501 lines; threshold 500" in findings[0].message


def test_size_threshold_must_be_positive_integer():
    with pytest.raises(ValueError, match="positive integer"):
        check_oversized_modules([], warning_threshold_lines=0)
    with pytest.raises(ValueError, match="positive integer"):
        check_oversized_modules([], warning_threshold_lines=True)
