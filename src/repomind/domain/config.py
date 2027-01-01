from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


DEFAULT_EXCLUDED_DIRS = {".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules", "dist", "build"}
MAX_SOURCE_FILE_BYTES = 1_000_000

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
        if not isinstance(data, dict):
            raise ValueError("RepoMind config must be a JSON object.")
        version = data.get("config_version", 1)
        if type(version) is not int or version != 1:
            raise ValueError(f"Unsupported config_version {version!r}; supported version is 1.")
        scan = data.get("scan", {})
        complexity = data.get("complexity", {})
        architecture = data.get("architecture", {})
        coupling = data.get("coupling", {})
        size = data.get("size", {})
        graph = data.get("graph", {})
        decomposition = data.get("decomposition", {})
        if not all(isinstance(value, dict) for value in (scan, complexity, architecture, coupling, size, graph, decomposition)):
            raise ValueError("'scan', 'complexity', 'coupling', 'size', 'graph', 'decomposition', and 'architecture' must be JSON objects.")

        excluded = scan.get("excluded_dirs", sorted(DEFAULT_EXCLUDED_DIRS))
        include = scan.get("include", [])
        exclude = scan.get("exclude", [])
        layers = architecture.get("layers")
        warning = complexity.get("warning_threshold", 10)
        error = complexity.get("error_threshold", 20)
        max_bytes = scan.get("max_source_file_bytes", MAX_SOURCE_FILE_BYTES)
        coupling_warning = coupling.get("warning_threshold", 8)
        size_warning = size.get("warning_threshold_lines", 500)
        graph_min_size = graph.get("min_component_size", 3)
        graph_min_density = graph.get("min_density", 0.5)
        decomposition_min_lines = decomposition.get("min_lines", 150)
        decomposition_min_symbols = decomposition.get("min_top_level_symbols", 4)
        decomposition_min_complexity = decomposition.get("min_complexity", 15)
        for name, value in (("scan.excluded_dirs", excluded), ("scan.include", include), ("scan.exclude", exclude)):
            if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
                raise ValueError(f"'{name}' must be a list of non-empty strings.")
        if architecture and (not isinstance(layers, list) or not layers or any(not isinstance(x, str) or not x.strip() for x in layers)):
            raise ValueError("'architecture.layers' must be a non-empty list of layer names.")
        if layers is not None and len(set(layers)) != len(layers):
            raise ValueError("Architecture layer names must be unique.")
        if type(warning) is not int or type(error) is not int or warning < 1 or error <= warning:
            raise ValueError("Complexity thresholds must be positive integers and error_threshold must exceed warning_threshold.")
        if type(max_bytes) is not int or max_bytes < 1:
            raise ValueError("'scan.max_source_file_bytes' must be a positive integer.")
        if type(coupling_warning) is not int or coupling_warning < 1:
            raise ValueError("'coupling.warning_threshold' must be a positive integer.")
        if type(size_warning) is not int or size_warning < 1:
            raise ValueError("'size.warning_threshold_lines' must be a positive integer.")
        if type(graph_min_size) is not int or graph_min_size < 2:
            raise ValueError("'graph.min_component_size' must be an integer of at least 2.")
        for name, value in (("decomposition.min_lines", decomposition_min_lines),
                            ("decomposition.min_top_level_symbols", decomposition_min_symbols),
                            ("decomposition.min_complexity", decomposition_min_complexity)):
            if type(value) is not int or value < 1:
                raise ValueError(f"'{name}' must be a positive integer.")
        if (isinstance(graph_min_density, bool) or not isinstance(graph_min_density, (int, float))
                or not 0 < graph_min_density <= 1):
            raise ValueError("'graph.min_density' must be a number greater than 0 and at most 1.")
        return cls(frozenset(excluded), tuple(include), tuple(exclude), tuple(layers) if layers is not None else None,
                   warning, error, max_bytes, coupling_warning, size_warning,
                   graph_min_size, float(graph_min_density), decomposition_min_lines,
                   decomposition_min_symbols, decomposition_min_complexity)

    def with_cli_patterns(
        self, include: list[str] | None = None, exclude: list[str] | None = None
    ) -> "AnalysisConfig":
        return AnalysisConfig(self.excluded_dirs, self.include_patterns + tuple(include or ()),
                              self.exclude_patterns + tuple(exclude or ()), self.architecture_layers,
                              self.complexity_warning_threshold, self.complexity_error_threshold,
                              self.max_source_file_bytes, self.coupling_warning_threshold,
                              self.size_warning_threshold_lines, self.graph_min_component_size,
                              self.graph_min_density, self.decomposition_min_lines,
                              self.decomposition_min_top_level_symbols, self.decomposition_min_complexity)
