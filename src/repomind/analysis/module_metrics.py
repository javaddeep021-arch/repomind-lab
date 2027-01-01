from __future__ import annotations

from repomind.domain.models import Dependency, ModuleMetrics, SourceFile


def _is_test_module(path: str) -> bool:
    """Keep test-only imports from distorting production coupling signals."""
    normalized = path.replace("\\", "/")
    parts = normalized.split("/")
    name = parts[-1]
    return any(part in {"test", "tests"} for part in parts[:-1]) or name.startswith("test_") or name.endswith("_test.py")


def calculate_module_metrics(
    files: list[SourceFile],
    dependencies: list[Dependency],
) -> list[ModuleMetrics]:
    """Calculate production-module fan-in/out, excluding conventional test modules."""
    python_paths = {
        item.path.as_posix()
        for item in files
        if item.language == "python" and not _is_test_module(item.path.as_posix())
    }
    incoming: dict[str, set[str]] = {path: set() for path in python_paths}
    outgoing: dict[str, set[str]] = {path: set() for path in python_paths}

    for edge in dependencies:
        if edge.source in python_paths and edge.target in python_paths:
            if edge.source != edge.target:
                outgoing[edge.source].add(edge.target)
                incoming[edge.target].add(edge.source)

    return [
        ModuleMetrics(file_path=path, fan_in=len(incoming[path]), fan_out=len(outgoing[path]))
        for path in sorted(python_paths)
    ]
