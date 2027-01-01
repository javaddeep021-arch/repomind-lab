"""Backward-compatible imports for dependency analysis operations."""

from repomind.analysis.cycle_detection import find_circular_dependencies
from repomind.analysis.dependency_resolver import (
    DependencyResolution,
    resolve_internal_dependencies,
    resolve_python_dependencies,
)

__all__ = [
    "DependencyResolution",
    "find_circular_dependencies",
    "resolve_internal_dependencies",
    "resolve_python_dependencies",
]
