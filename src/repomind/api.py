from pathlib import Path

from repomind.application.use_cases.pipeline import run_analysis
from repomind.domain.config import AnalysisConfig
from repomind.domain.models import AnalysisResult
from repomind.infrastructure.composition import build_default_analysis_services


def analyze_repository(
    root: str | Path, config: AnalysisConfig | None = None,
) -> AnalysisResult:
    """Public convenience API; composes the default adapters around the application pipeline."""
    resolved_root = Path(root).expanduser().resolve()
    if config is None and (resolved_root / "repomind.json").is_file():
        options = AnalysisConfig.from_file(resolved_root / "repomind.json")
    else:
        options = config or AnalysisConfig()
    return run_analysis(resolved_root, options, build_default_analysis_services())
