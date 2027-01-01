from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path

from repomind.domain.config_defaults import DEFAULT_EXCLUDED_DIRS, MAX_SOURCE_FILE_BYTES
from repomind.domain.config_loader import parse_config_data


@dataclass(frozen=True)
class AnalysisConfig:
    """Validated, versioned options controlling a repository analysis."""

    excluded_dirs: frozenset[str] = field(default_factory=lambda: frozenset(DEFAULT_EXCLUDED_DIRS))
    include_patterns: tuple[str, ...] = ()
    exclude_patterns: tuple[str, ...] = ()
    architecture_layers: tuple[str, ...] | None = None
    complexity_warning_threshold: int = 10
    complexity_error_threshold: int = 20
    max_source_file_bytes: int = MAX_SOURCE_FILE_BYTES
    coupling_warning_threshold: int = 8
    size_warning_threshold_lines: int = 500
    graph_min_component_size: int = 3
    graph_min_density: float = 0.5
    decomposition_min_lines: int = 150
    decomposition_min_top_level_symbols: int = 4
    decomposition_min_complexity: int = 15

    @classmethod
    def from_file(cls, path: str | Path) -> "AnalysisConfig":
        config_path = Path(path).expanduser()
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError(f"Invalid RepoMind config '{config_path}': {error}") from error
        return cls(**parse_config_data(data))

    def with_cli_patterns(
        self, include: list[str] | None = None, exclude: list[str] | None = None
    ) -> "AnalysisConfig":
        return replace(
            self,
            include_patterns=self.include_patterns + tuple(include or ()),
            exclude_patterns=self.exclude_patterns + tuple(exclude or ()),
        )
