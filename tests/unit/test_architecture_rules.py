from repomind.analysis.architecture_rules import check_architecture_rules, load_architecture_layers
from repomind.domain.models import Dependency


def test_flags_dependency_from_inner_to_outer_layer():
    edges = [Dependency("src/app/domain/model.py", "src/app/infrastructure/db.py", "internal-python-import")]
    findings = check_architecture_rules(edges, ["domain", "application", "infrastructure"])
    assert len(findings) == 1
    assert findings[0].rule_id == "ARCH001"
    assert findings[0].file_path == "src/app/domain/model.py"
    assert findings[0].severity == "warning"


def test_allows_inward_and_same_layer_dependencies():
    edges = [
        Dependency("src/app/application/service.py", "src/app/domain/model.py", "internal-python-import"),
        Dependency("src/app/domain/a.py", "src/app/domain/b.py", "internal-python-import"),
    ]
    assert check_architecture_rules(edges, ["domain", "application", "infrastructure"]) == []


def test_ignores_external_edges_and_unknown_layers():
    edges = [
        Dependency("src/app/domain/model.py", "thirdparty.lib", "python-import"),
        Dependency("src/app/misc/a.py", "src/app/infrastructure/db.py", "internal-python-import"),
    ]
    assert check_architecture_rules(edges, ["domain", "application", "infrastructure"]) == []


def test_loads_layer_order_from_json(tmp_path):
    (tmp_path / "repomind.json").write_text(
        '{"architecture": {"layers": ["domain", "application", "infrastructure"]}}',
        encoding="utf-8",
    )
    assert load_architecture_layers(tmp_path) == ["domain", "application", "infrastructure"]


def test_missing_config_disables_architecture_rules(tmp_path):
    assert load_architecture_layers(tmp_path) is None


def test_rejects_duplicate_architecture_layers(tmp_path):
    (tmp_path / "repomind.json").write_text(
        '{"architecture": {"layers": ["domain", "domain"]}}', encoding="utf-8"
    )
    try:
        load_architecture_layers(tmp_path)
    except ValueError as error:
        assert "must be unique" in str(error)
    else:
        raise AssertionError("Expected invalid duplicate layers to be rejected")


def test_rejects_non_object_architecture_config(tmp_path):
    (tmp_path / "repomind.json").write_text("[]", encoding="utf-8")
    try:
        load_architecture_layers(tmp_path)
    except ValueError as error:
        assert "'architecture' must be a JSON object" in str(error)
    else:
        raise AssertionError("Expected invalid architecture config to be rejected")
