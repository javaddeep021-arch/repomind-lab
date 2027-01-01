import json

from repomind.cli.main import main


def test_cli_emits_json_report(tmp_path, monkeypatch, capsys):
    (tmp_path / "hello.py").write_text("print('hello')\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--json"])

    assert main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["schema_version"] == 1
    assert report["file_count"] == 1
    assert report["total_lines"] == 1
    assert report["languages"] == {"python": 1}
    assert report["files"][0]["path"] == "hello.py"
    assert report["health_score"] == 100
    assert report["health_label"] == "excellent"


def test_cli_returns_error_for_missing_directory(tmp_path, monkeypatch, capsys):
    missing = tmp_path / "does-not-exist"
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(missing)])

    assert main() == 2
    assert "does not exist" in capsys.readouterr().out


def test_cli_writes_markdown_report(tmp_path, monkeypatch, capsys):
    (tmp_path / "hello.py").write_text("print('hello')\n", encoding="utf-8")
    output = tmp_path / "reports" / "analysis.md"
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--markdown", str(output)])

    assert main() == 0
    assert output.exists()
    assert "# RepoMind analysis report" in output.read_text(encoding="utf-8")
    assert "**Source files:** 1" in output.read_text(encoding="utf-8")
    assert "Markdown report written to:" in capsys.readouterr().out


def test_cli_returns_clear_error_for_invalid_architecture_config(tmp_path, monkeypatch, capsys):
    (tmp_path / "sample.py").write_text("value = 1\n", encoding="utf-8")
    (tmp_path / "repomind.json").write_text(
        '{"architecture": {"layers": []}}', encoding="utf-8"
    )
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path)])

    assert main() == 2
    output = capsys.readouterr().out
    assert output.startswith("error:")
    assert "'architecture.layers' must be a non-empty list" in output



def test_repository_analysis_collects_function_complexity(tmp_path):
    from repomind.application.use_cases.analyze_repository import analyze_repository

    (tmp_path / "sample.py").write_text(
        "def plain():\n"
        "    return 1\n\n"
        "def branch(flag):\n"
        "    if flag:\n"
        "        return 1\n"
        "    return 0\n",
        encoding="utf-8",
    )

    result = analyze_repository(tmp_path)

    assert [(item.name, item.score) for item in result.complexity] == [
        ("plain", 1),
        ("branch", 2),
    ]



def test_cli_json_includes_function_complexity(tmp_path, monkeypatch, capsys):
    (tmp_path / "sample.py").write_text(
        "def decide(flag):\n"
        "    if flag:\n"
        "        return 1\n"
        "    return 0\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--json"])

    assert main() == 0
    report = json.loads(capsys.readouterr().out)

    assert report["complexity_count"] == 1
    assert report["complexity"] == [{
        "name": "decide",
        "file_path": "sample.py",
        "line": 1,
        "end_line": 4,
        "score": 2,
        "level": "low",
    }]


def test_cli_json_reports_empty_complexity_collection(tmp_path, monkeypatch, capsys):
    (tmp_path / "notes.txt").write_text("not Python\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--json"])

    assert main() == 0
    report = json.loads(capsys.readouterr().out)

    assert report["complexity_count"] == 0
    assert report["complexity"] == []


def test_pdf_option_is_available():
    from repomind.cli.main import build_parser

    args = build_parser().parse_args(["analyze", ".", "--pdf", "reports/result.pdf"])
    assert args.pdf == "reports/result.pdf"


def test_cli_include_flag_filters_source_files(tmp_path, monkeypatch, capsys):
    (tmp_path / "keep.py").write_text("pass\n", encoding="utf-8")
    (tmp_path / "skip.py").write_text("pass\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--include", "keep.py", "--json"])
    assert main() == 0
    report = json.loads(capsys.readouterr().out)
    assert [item["path"] for item in report["files"]] == ["keep.py"]


def test_cli_loads_custom_config_file(tmp_path, monkeypatch, capsys):
    (tmp_path / "one.py").write_text("pass\n", encoding="utf-8")
    (tmp_path / "two.py").write_text("pass\n", encoding="utf-8")
    config = tmp_path / "custom.json"
    config.write_text('{"config_version": 1, "scan": {"include": ["one.py"]}}', encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--config", str(config), "--json"])
    assert main() == 0
    report = json.loads(capsys.readouterr().out)
    assert [item["path"] for item in report["files"]] == ["one.py"]
def test_cli_only_renders_requested_formats(tmp_path, monkeypatch, capsys):
    import repomind.cli.main as cli

    (tmp_path / "sample.py").write_text("pass\n", encoding="utf-8")
    output = tmp_path / "report.md"

    def unexpected(*args, **kwargs):
        raise AssertionError("unrequested renderer was invoked")

    monkeypatch.setattr(cli, "render_html_report", unexpected)
    monkeypatch.setattr(cli, "render_dependency_graph_dot", unexpected)
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--markdown", str(output)])

    assert cli.main() == 0
    assert output.is_file()
    assert "Markdown report written to:" in capsys.readouterr().out


def test_missing_pdf_dependency_preflight_writes_no_other_reports(tmp_path, monkeypatch, capsys):
    import repomind.cli.main as cli

    (tmp_path / "sample.py").write_text("pass\n", encoding="utf-8")
    markdown = tmp_path / "report.md"
    pdf = tmp_path / "report.pdf"

    def missing_reportlab():
        raise RuntimeError("PDF reporting requires ReportLab")

    monkeypatch.setattr(cli, "ensure_pdf_available", missing_reportlab)
    monkeypatch.setattr("sys.argv", [
        "repomind", "analyze", str(tmp_path), "--markdown", str(markdown), "--pdf", str(pdf)
    ])

    assert cli.main() == 2
    assert not markdown.exists()
    assert not pdf.exists()
    assert "requires ReportLab" in capsys.readouterr().out


def test_json_report_separates_raw_imports_and_internal_dependencies(tmp_path, monkeypatch, capsys):
    (tmp_path / "app.py").write_text("import json\nfrom core import run\nfrom core.missing import missing\n", encoding="utf-8")
    (tmp_path / "core.py").write_text("def run(): pass\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--json"])

    assert main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["schema_version"] == 1
    assert len(report["imports"]) == 3
    assert len(report["dependencies"]) == 1
    assert report["unresolved_import_count"] == 1
    assert report["unresolved_imports"][0]["target"] == "core.missing"


def test_cli_baseline_comparison_is_included_in_json(tmp_path, monkeypatch, capsys):
    baseline = tmp_path / "baseline.json"
    baseline.write_text(json.dumps({
        "schema_version": 1,
        "health_score": 90,
        "findings": [{
            "rule_id": "CYC001", "message": "old cycle", "file_path": "old.py",
            "line": 1, "severity": "warning",
        }],
    }), encoding="utf-8")
    (tmp_path / "sample.py").write_text("value = 1\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", [
        "repomind", "analyze", str(tmp_path), "--baseline", str(baseline), "--json"
    ])

    assert main() == 0
    report = json.loads(capsys.readouterr().out)
    comparison = report["baseline_comparison"]
    assert comparison["new_finding_count"] == 0
    assert comparison["resolved_finding_count"] == 1
    assert comparison["health_score_delta"] == 10


def test_cli_invalid_baseline_fails_before_writing_reports(tmp_path, monkeypatch, capsys):
    (tmp_path / "sample.py").write_text("pass\n", encoding="utf-8")
    baseline = tmp_path / "invalid.json"
    baseline.write_text('{"schema_version": 99, "health_score": 90, "findings": []}', encoding="utf-8")
    output = tmp_path / "report.md"
    monkeypatch.setattr("sys.argv", [
        "repomind", "analyze", str(tmp_path), "--baseline", str(baseline),
        "--markdown", str(output),
    ])

    assert main() == 2
    assert not output.exists()
    assert "Unsupported baseline schema_version" in capsys.readouterr().out


def test_cli_git_history_is_opt_in_and_included_in_json(tmp_path, monkeypatch, capsys):
    import subprocess

    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.name", "RepoMind Test")
    git("config", "user.email", "test@example.invalid")
    (tmp_path / "sample.py").write_text("pass\n", encoding="utf-8")
    git("add", "sample.py")
    git("commit", "-qm", "initial")

    monkeypatch.setattr("sys.argv", [
        "repomind", "analyze", str(tmp_path), "--git-history", "--git-history-days", "3650", "--json"
    ])
    assert main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["git_history"]["commit_count"] == 1
    assert report["git_history"]["files_changed"] == 1
    assert report["git_history"]["hotspots"][0]["path"] == "sample.py"


def test_cli_git_history_rejects_non_repository(tmp_path, monkeypatch, capsys):
    (tmp_path / "sample.py").write_text("pass\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--git-history"])
    assert main() == 2
    assert "Could not read Git history" in capsys.readouterr().out


def test_cli_history_appends_and_reports_quality_trend(tmp_path, monkeypatch, capsys):
    source = tmp_path / "sample.py"
    source.write_text("value = 1\n", encoding="utf-8")
    history = tmp_path / "reports" / "quality.jsonl"

    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--history", str(history), "--json"])
    assert main() == 0
    first = json.loads(capsys.readouterr().out)
    assert first["quality_history"]["previous_run"] is False

    source.write_text("value = 1\nvalue = 2\n", encoding="utf-8")
    assert main() == 0
    second = json.loads(capsys.readouterr().out)
    assert second["quality_history"]["previous_run"] is True
    assert second["quality_history"]["recorded_runs"] == 2
    assert second["quality_history"]["total_lines_delta"] == 1
    assert len(history.read_text(encoding="utf-8").splitlines()) == 2


def test_cli_invalid_history_fails_before_report_output(tmp_path, monkeypatch, capsys):
    (tmp_path / "sample.py").write_text("pass\n", encoding="utf-8")
    history = tmp_path / "history.jsonl"
    history.write_text("not json\n", encoding="utf-8")
    output = tmp_path / "report.md"
    monkeypatch.setattr("sys.argv", [
        "repomind", "analyze", str(tmp_path), "--history", str(history), "--markdown", str(output)
    ])
    assert main() == 2
    assert not output.exists()
    assert "Invalid history JSON" in capsys.readouterr().out
