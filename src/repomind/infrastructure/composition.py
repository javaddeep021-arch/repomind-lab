from pathlib import Path

from repomind.application.ports import AnalysisServices
from repomind.domain.config import AnalysisConfig
from repomind.domain.models import AnalysisResult
from repomind.infrastructure.filesystem.scanner import scan_repository
from repomind.infrastructure.python_ast.analyzer import StandardLibraryPythonAnalyzer


class FilesystemRepositoryScanner:
    """Filesystem-backed implementation of the repository scanner port."""

    def scan(self, root: Path, config: AnalysisConfig) -> AnalysisResult:
        return scan_repository(
            root,
            excluded_dirs=set(config.excluded_dirs),
            include_patterns=config.include_patterns,
            exclude_patterns=config.exclude_patterns,
            max_source_file_bytes=config.max_source_file_bytes,
        )


def build_default_analysis_services() -> AnalysisServices:
    """Composition root for the built-in filesystem and Python AST adapters."""
    return AnalysisServices(
        scanner=FilesystemRepositoryScanner(),
        python_analyzer=StandardLibraryPythonAnalyzer(),
    )
