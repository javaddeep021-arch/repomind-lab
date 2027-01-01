from repomind.analysis.complexity_rules import check_complexity
from repomind.domain.models import FunctionComplexity


def test_ignores_low_and_moderate_complexity():
    functions = [
        FunctionComplexity("small", "a.py", 1, 3, 5),
        FunctionComplexity("medium", "b.py", 4, 12, 10),
    ]
    assert check_complexity(functions) == []


def test_warns_for_high_complexity():
    findings = check_complexity([
        FunctionComplexity("complex_task", "app.py", 8, 40, 11)
    ])
    assert len(findings) == 1
    assert findings[0].rule_id == "COMPLEXITY001"
    assert findings[0].severity == "warning"
    assert findings[0].file_path == "app.py"
    assert findings[0].line == 8
    assert "score 11" in findings[0].message


def test_uses_error_for_very_high_complexity():
    findings = check_complexity([
        FunctionComplexity("critical_path", "core.py", 20, 90, 21)
    ])
    assert len(findings) == 1
    assert findings[0].severity == "error"
    assert "very high" in findings[0].message


def test_returns_findings_in_input_order():
    functions = [
        FunctionComplexity("first", "z.py", 1, 20, 12),
        FunctionComplexity("second", "a.py", 2, 30, 22),
    ]
    findings = check_complexity(functions)
    assert [item.file_path for item in findings] == ["z.py", "a.py"]
