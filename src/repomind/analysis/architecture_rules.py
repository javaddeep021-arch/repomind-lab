from __future__ import annotations

import json
from pathlib import Path

from repomind.domain.models import Dependency, Finding


def load_architecture_layers(root: Path) -> list[str] | None:
    """Load ordered architecture layers from an optional repomind.json file."""
    config_path = root / "repomind.json"
    if not config_path.is_file():
        return None
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"Invalid RepoMind config '{config_path}': {error}") from error

    architecture = data.get("architecture", {}) if isinstance(data, dict) else None
    if not isinstance(architecture, dict):
        raise ValueError("'architecture' must be a JSON object.")
    layers = architecture.get("layers")
    if not isinstance(layers, list) or not layers:
        raise ValueError("'architecture.layers' must be a non-empty list of layer names.")
    if any(not isinstance(item, str) or not item.strip() for item in layers):
        raise ValueError("Every architecture layer must be a non-empty string.")
    if len(set(layers)) != len(layers):
        raise ValueError("Architecture layer names must be unique.")
    return layers


def check_architecture_rules(
    dependencies: list[Dependency], layers: list[str] | None,
) -> list[Finding]:
    """Enforce inward dependency direction using ordered layer names.

    The first layer is the innermost. A source may depend on its own layer
    or any earlier layer, but never on a later (more external) layer.
    """
    if not layers:
        return []
    order = {name: index for index, name in enumerate(layers)}
    findings: list[Finding] = []

    def layer_for(path: str) -> str | None:
        parts = Path(path).parts
        return next((part for part in parts if part in order), None)

    for edge in dependencies:
        if edge.kind != "internal-python-import":
            continue
        source_layer = layer_for(edge.source)
        target_layer = layer_for(edge.target)
        if source_layer is None or target_layer is None:
            continue
        if order[source_layer] < order[target_layer]:
            findings.append(Finding(
                rule_id="ARCH001",
                message=(f"Layer '{source_layer}' must not depend on outer layer "
                         f"'{target_layer}'. Dependency direction is inward."),
                file_path=edge.source,
                severity="warning",
            ))
    return findings
