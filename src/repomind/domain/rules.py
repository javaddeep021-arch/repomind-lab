from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class RuleDefinition:
    rule_id: str
    title: str
    severity: Severity
    description: str


RULES: dict[str, RuleDefinition] = {
    "ARCH001": RuleDefinition(
        "ARCH001", "Architecture layer direction", Severity.WARNING,
        "An inner architecture layer depends on a more external layer.",
    ),
    "GRAPH001": RuleDefinition(
        "GRAPH001", "Dense dependency component", Severity.WARNING,
        "A strongly connected group of production modules exceeds the configured size and internal edge-density thresholds.",
    ),
    "CYC001": RuleDefinition(
        "CYC001", "Circular dependency", Severity.WARNING,
        "Two or more internal modules form a directed dependency cycle.",
    ),
    "PY001": RuleDefinition(
        "PY001", "Python source read error", Severity.INFO,
        "A Python source file could not be decoded or read.",
    ),
    "PY002": RuleDefinition(
        "PY002", "Python syntax error", Severity.WARNING,
        "A Python source file contains invalid syntax.",
    ),
    "MOD001": RuleDefinition(
        "MOD001", "Possible module decomposition candidate", Severity.WARNING,
        "A large Python module has multiple top-level declarations and multiple complex top-level functions; review cohesion and possible extraction boundaries.",
    ),
    "SIZE001": RuleDefinition(
        "SIZE001", "Oversized source module", Severity.WARNING,
        "A source file reaches the configured physical-line threshold; review its responsibilities.",
    ),
    "COUPLING001": RuleDefinition(
        "COUPLING001", "High module coupling", Severity.WARNING,
        "A Python module has a combined fan-in and fan-out at or above the configured threshold.",
    ),
    "COMPLEXITY001": RuleDefinition(
        "COMPLEXITY001", "High cyclomatic complexity", Severity.WARNING,
        "A Python function exceeds the configured complexity threshold.",
    ),
    "DEP002": RuleDefinition(
        "DEP002", "Ambiguous module name", Severity.WARNING,
        "Multiple source files resolve to the same Python module name.",
    ),
    "DEP003": RuleDefinition(
        "DEP003", "Unresolved internal import", Severity.INFO,
        "An import appears to target a repository package but could not be resolved.",
    ),
}
