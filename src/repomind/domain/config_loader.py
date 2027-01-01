from __future__ import annotations

from typing import Any

from repomind.domain.config_defaults import DEFAULT_EXCLUDED_DIRS, MAX_SOURCE_FILE_BYTES


def _section(data: dict[str, Any], name: str) -> dict[str, Any]:
    value = data.get(name, {})
    if not isinstance(value, dict):
        raise ValueError(
            "'scan', 'complexity', 'coupling', 'size', 'graph', "
            "'decomposition', and 'architecture' must be JSON objects."
        )
    return value


def _positive_int(value: Any, name: str, minimum: int = 1) -> int:
    if type(value) is not int or value < minimum:
        qualifier = f"at least {minimum}" if minimum > 1 else "positive"
        raise ValueError(f"'{name}' must be an integer {qualifier}.")
    return value


def _string_list(value: Any, name: str) -> list[str]:
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise ValueError(f"'{name}' must be a list of non-empty strings.")
    return value


def _parse_scan(scan: dict[str, Any]) -> dict[str, Any]:
    excluded = _string_list(
        scan.get("excluded_dirs", sorted(DEFAULT_EXCLUDED_DIRS)), "scan.excluded_dirs"
    )
    include = _string_list(scan.get("include", []), "scan.include")
    exclude = _string_list(scan.get("exclude", []), "scan.exclude")
    max_bytes = _positive_int(
        scan.get("max_source_file_bytes", MAX_SOURCE_FILE_BYTES),
        "scan.max_source_file_bytes",
    )
    return {
        "excluded_dirs": frozenset(excluded),
        "include_patterns": tuple(include),
        "exclude_patterns": tuple(exclude),
        "max_source_file_bytes": max_bytes,
    }


def _parse_architecture(architecture: dict[str, Any]) -> tuple[str, ...] | None:
    layers = architecture.get("layers")
    if architecture and (
        not isinstance(layers, list)
        or not layers
        or any(not isinstance(item, str) or not item.strip() for item in layers)
    ):
        raise ValueError("'architecture.layers' must be a non-empty list of layer names.")
    if layers is not None and len(set(layers)) != len(layers):
        raise ValueError("Architecture layer names must be unique.")
    return tuple(layers) if layers is not None else None


def _parse_complexity(complexity: dict[str, Any]) -> tuple[int, int]:
    warning = complexity.get("warning_threshold", 10)
    error = complexity.get("error_threshold", 20)
    if type(warning) is not int or type(error) is not int or warning < 1 or error <= warning:
        raise ValueError(
            "Complexity thresholds must be positive integers and "
            "error_threshold must exceed warning_threshold."
        )
    return warning, error


def _parse_graph(graph: dict[str, Any]) -> tuple[int, float]:
    min_size = _positive_int(graph.get("min_component_size", 3), "graph.min_component_size", 2)
    density = graph.get("min_density", 0.5)
    if (
        isinstance(density, bool)
        or not isinstance(density, (int, float))
        or not 0 < density <= 1
    ):
        raise ValueError("'graph.min_density' must be a number greater than 0 and at most 1.")
    return min_size, float(density)


def parse_config_data(data: Any) -> dict[str, Any]:
    """Validate versioned config data and return AnalysisConfig constructor fields."""
    if not isinstance(data, dict):
        raise ValueError("RepoMind config must be a JSON object.")
    version = data.get("config_version", 1)
    if type(version) is not int or version != 1:
        raise ValueError(f"Unsupported config_version {version!r}; supported version is 1.")

    sections = {
        name: _section(data, name)
        for name in ("scan", "complexity", "architecture", "coupling", "size", "graph", "decomposition")
    }
    scan_values = _parse_scan(sections["scan"])
    warning, error = _parse_complexity(sections["complexity"])
    layers = _parse_architecture(sections["architecture"])
    graph_size, graph_density = _parse_graph(sections["graph"])

    coupling = _positive_int(
        sections["coupling"].get("warning_threshold", 8), "coupling.warning_threshold"
    )
    size = _positive_int(
        sections["size"].get("warning_threshold_lines", 500), "size.warning_threshold_lines"
    )
    decomposition = sections["decomposition"]
    decomposition_values = {
        "decomposition_min_lines": _positive_int(
            decomposition.get("min_lines", 150), "decomposition.min_lines"
        ),
        "decomposition_min_top_level_symbols": _positive_int(
            decomposition.get("min_top_level_symbols", 4),
            "decomposition.min_top_level_symbols",
        ),
        "decomposition_min_complexity": _positive_int(
            decomposition.get("min_complexity", 15), "decomposition.min_complexity"
        ),
    }
    return {
        **scan_values,
        "architecture_layers": layers,
        "complexity_warning_threshold": warning,
        "complexity_error_threshold": error,
        "coupling_warning_threshold": coupling,
        "size_warning_threshold_lines": size,
        "graph_min_component_size": graph_size,
        "graph_min_density": graph_density,
        **decomposition_values,
    }
