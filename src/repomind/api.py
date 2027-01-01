from pathlib import Path

from repomind.application.use_cases.pipeline import run_analysis
from repomind.domain.config import AnalysisConfig
from repomind.domain.models import AnalysisResult
from repomind.infrastructure.composition import build_default_analysis_services


def analyze_repository(
    root: str | Path, config: AnalysisConfig | None = None,
) -> AnalysisResult:
    """Analyze a local source repository and return a structured result.

    ``root`` must identify an existing directory. If ``config`` is omitted,
    ``repomind.json`` in that directory is loaded when present; otherwise the
    default analysis configuration is used. An explicit ``config`` always
    takes precedence over the repository configuration file.

    The function performs read-only analysis and does not write reports or
    modify repository files.
    """
    if config is not None and not isinstance(config, AnalysisConfig):
        raise TypeError("config must be an AnalysisConfig instance or None")

    resolved_root = Path(root).expanduser().resolve()
    if config is None and (resolved_root / "repomind.json").is_file():
        options = AnalysisConfig.from_file(resolved_root / "repomind.json")
    else:
        options = config if config is not None else AnalysisConfig()
    return run_analysis(resolved_root, options, build_default_analysis_services())
