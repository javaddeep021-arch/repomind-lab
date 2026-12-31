from __future__ import annotations

from repomind.domain.models import Dependency, ModuleMetrics, SourceFile


def calculate_module_metrics(
    files: list[SourceFile],
    dependencies: list[Dependency],
) -> list[ModuleMetrics]:
    """Calculate unique internal dependency fan-in and fan-out per Python file."""
    python_paths = {
        item.path.as_posix()
        for item in files
        if item.language == "python"
    }
    incoming: dict[str, set[str]] = {path: set() for path in python_paths}
    outgoing: dict[str, set[str]] = {path: set() for path in python_paths}

    for edge in dependencies:
        if edge.kind != "internal-python-import":
            continue
        if edge.source in python_paths and edge.target in python_paths:
            if edge.source != edge.target:
                outgoing[edge.source].add(edge.target)
                incoming[edge.target].add(edge.source)

    return [
        ModuleMetrics(file_path=path, fan_in=len(incoming[path]), fan_out=len(outgoing[path]))
        for path in sorted(python_paths)
    ]
