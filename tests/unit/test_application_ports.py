from pathlib import Path

from repomind.application.ports import AnalysisServices
from repomind.application.use_cases.pipeline import run_analysis
from repomind.domain.config import AnalysisConfig
from repomind.domain.models import AnalysisResult


class FakeScanner:
    def __init__(self):
        self.called = False

    def scan(self, root: Path, config: AnalysisConfig) -> AnalysisResult:
        self.called = True
        return AnalysisResult()


class FakePythonAnalyzer:
    def __init__(self):
        self.calls = []

    def parse(self, root, files):
        self.calls.append("parse")
        return []

    def imports(self, root, files, modules):
        self.calls.append("imports")
        return [], []

    def symbols(self, root, files, modules):
        self.calls.append("symbols")
        return []

    def complexity(self, root, files, modules):
        self.calls.append("complexity")
        return []


def test_application_pipeline_uses_injected_ports(tmp_path):
    scanner = FakeScanner()
    analyzer = FakePythonAnalyzer()
    services = AnalysisServices(scanner=scanner, python_analyzer=analyzer)

    result = run_analysis(tmp_path, AnalysisConfig(), services)

    assert scanner.called
    assert analyzer.calls == ["parse", "imports", "symbols", "complexity"]
    assert result.files == []


def test_application_pipeline_has_no_infrastructure_imports():
    import ast

    source = Path(__file__).parents[2] / "src/repomind/application/use_cases/pipeline.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)
        elif isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
    assert not any(name.startswith("repomind.infrastructure") for name in imported)
