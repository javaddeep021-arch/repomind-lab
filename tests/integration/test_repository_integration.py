import json
from pathlib import Path

from repomind.api import analyze_repository
from repomind.cli.main import main
from repomind.reporting.dependency_graph import render_dependency_graph_dot
from repomind.reporting.html import render_html_report
from repomind.reporting.markdown import render_markdown_report


def _create_multi_package_repository(root: Path) -> None:
    files = {
        "src/shop/__init__.py": "",
        "src/shop/domain/__init__.py": "",
        "src/shop/domain/model.py": (
            "import shop.infrastructure.db\n"
            "def validate(value):\n"
            + "".join(
                f"    if value == {index}:\n        value += 1\n"
                for index in range(11)
            )
            + "    return value\n"
        ),
        "src/shop/application/__init__.py": "",
        "src/shop/application/service.py": (
            "import shop.domain.model\n"
            "import shop.infrastructure.db\n"
            "from shop.missing import missing_item\n"
        ),
        "src/shop/infrastructure/__init__.py": "",
        "src/shop/infrastructure/db.py": "import shop.application.service\n",
    }
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    (root / "repomind.json").write_text(json.dumps({
        "config_version": 1,
        "scan": {"include": ["src/**/*.py"]},
        "architecture": {"layers": ["domain", "application", "infrastructure"]},
        "complexity": {"warning_threshold": 5, "error_threshold": 10},
    }), encoding="utf-8")


def test_multi_package_analysis_and_all_report_formats_are_deterministic(tmp_path, monkeypatch, capsys):
    import pytest

    pytest.importorskip("reportlab")
    _create_multi_package_repository(tmp_path)
    reports = tmp_path / "generated"
    json_path = reports / "analysis.json"
    markdown_path = reports / "analysis.md"
    html_path = reports / "analysis.html"
    pdf_path = reports / "analysis.pdf"
    dot_path = reports / "dependencies.dot"

    monkeypatch.setattr("sys.argv", [
        "repomind", "analyze", str(tmp_path),
        "--json", "--markdown", str(markdown_path),
        "--html", str(html_path), "--pdf", str(pdf_path),
        "--graph-dot", str(dot_path),
    ])
    assert main() == 0
    output = capsys.readouterr().out
    payload = json.loads(output[output.index("{"):])
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    assert payload["schema_version"] == 1
    assert payload["raw_import_count"] >= 4
    assert payload["internal_dependency_count"] >= 3
    assert payload["unresolved_import_count"] == 1
    rule_ids = {item["rule_id"] for item in payload["findings"]}
    assert {"ARCH001", "CYC001", "DEP003", "COMPLEXITY001"} <= rule_ids
    for path in (json_path, markdown_path, html_path, pdf_path, dot_path):
        assert path.is_file() and path.stat().st_size > 0
    assert pdf_path.read_bytes().startswith(b"%PDF-")
    assert "CYC001" in markdown_path.read_text(encoding="utf-8")
    assert "DEP003" in html_path.read_text(encoding="utf-8")
    assert "shop/application/service.py" in dot_path.read_text(encoding="utf-8")

    result = analyze_repository(tmp_path)
    repeated = analyze_repository(tmp_path)
    assert result.to_dict() == repeated.to_dict()
    assert markdown_path.read_text(encoding="utf-8") == render_markdown_report(result, tmp_path)
    assert html_path.read_text(encoding="utf-8") == render_html_report(result, tmp_path)
    assert dot_path.read_text(encoding="utf-8") == render_dependency_graph_dot(result.dependencies)

    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path)])
    assert main() == 0
    assert "Unresolved local imports: 1" in capsys.readouterr().out


def test_invalid_configuration_and_missing_path_return_cli_errors(tmp_path, monkeypatch, capsys):
    _create_multi_package_repository(tmp_path)
    (tmp_path / "repomind.json").write_text('{"config_version": 99}', encoding="utf-8")
    output = tmp_path / "should-not-exist.md"
    monkeypatch.setattr("sys.argv", [
        "repomind", "analyze", str(tmp_path), "--markdown", str(output)
    ])
    assert main() == 2
    assert not output.exists()
    assert "Unsupported config_version" in capsys.readouterr().out

    missing = tmp_path / "missing-repository"
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(missing)])
    assert main() == 2
    assert "does not exist" in capsys.readouterr().out
