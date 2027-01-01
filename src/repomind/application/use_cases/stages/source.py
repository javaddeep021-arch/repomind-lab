from __future__ import annotations

from pathlib import Path

from repomind.application.ports import AnalysisServices, ParsedPythonModule
from repomind.domain.models import AnalysisResult


def extract_python_data(
    root: Path, result: AnalysisResult, services: AnalysisServices,
) -> list[ParsedPythonModule]:
    """Run the injected Python adapter and attach its initial findings."""
    modules = services.python_analyzer.parse(root, result.files)
    imports, parser_findings = services.python_analyzer.imports(root, result.files, modules)
    result.imports.extend(imports)
    result.findings.extend(parser_findings)
    return modules
