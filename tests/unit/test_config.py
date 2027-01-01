import json

import pytest

from repomind.domain.config import AnalysisConfig


def test_loads_versioned_config_and_legacy_architecture_shape(tmp_path):
    path = tmp_path / "repomind.json"
    path.write_text(json.dumps({"architecture": {"layers": ["domain", "application"]}}), encoding="utf-8")
    config = AnalysisConfig.from_file(path)
    assert config.architecture_layers == ("domain", "application")
    assert config.complexity_warning_threshold == 10
    assert config.max_source_file_bytes == 1_000_000


def test_loads_scan_and_complexity_options(tmp_path):
    path = tmp_path / "repomind.json"
    path.write_text(json.dumps({
        "config_version": 1,
        "scan": {"excluded_dirs": ["vendor"], "include": ["src/**/*.py"],
                 "exclude": ["src/**/generated.py"], "max_source_file_bytes": 2048},
        "complexity": {"warning_threshold": 5, "error_threshold": 9},
        "architecture": {"layers": ["domain", "application"]},
    }), encoding="utf-8")
    config = AnalysisConfig.from_file(path)
    assert config.excluded_dirs == frozenset({"vendor"})
    assert config.include_patterns == ("src/**/*.py",)
    assert config.exclude_patterns == ("src/**/generated.py",)
    assert config.complexity_warning_threshold == 5
    assert config.complexity_error_threshold == 9
    assert config.max_source_file_bytes == 2048


def test_rejects_unsupported_config_version(tmp_path):
    path = tmp_path / "repomind.json"
    path.write_text('{"config_version": 2}', encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported config_version"):
        AnalysisConfig.from_file(path)


def test_rejects_invalid_complexity_thresholds(tmp_path):
    path = tmp_path / "repomind.json"
    path.write_text('{"complexity": {"warning_threshold": 10, "error_threshold": 10}}', encoding="utf-8")
    with pytest.raises(ValueError, match="Complexity thresholds"):
        AnalysisConfig.from_file(path)


def test_cli_patterns_extend_config_patterns():
    config = AnalysisConfig(include_patterns=("src/*.py",)).with_cli_patterns(
        include=["tests/*.py"], exclude=["tests/data.py"]
    )
    assert config.include_patterns == ("src/*.py", "tests/*.py")
    assert config.exclude_patterns == ("tests/data.py",)


def test_analysis_automatically_loads_repository_config(tmp_path):
    from repomind.application.use_cases.analyze_repository import analyze_repository

    (tmp_path / "included.py").write_text("pass\n", encoding="utf-8")
    (tmp_path / "ignored.py").write_text("pass\n", encoding="utf-8")
    (tmp_path / "repomind.json").write_text(
        '{"scan": {"include": ["included.py"]}}', encoding="utf-8"
    )
    result = analyze_repository(tmp_path)
    assert [item.path.as_posix() for item in result.files] == ["included.py"]


def test_loads_and_validates_coupling_threshold(tmp_path):
    path = tmp_path / "repomind.json"
    path.write_text('{"coupling": {"warning_threshold": 12}}', encoding="utf-8")
    config = AnalysisConfig.from_file(path)
    assert config.coupling_warning_threshold == 12
    assert config.with_cli_patterns().coupling_warning_threshold == 12

    path.write_text('{"coupling": {"warning_threshold": 0}}', encoding="utf-8")
    with pytest.raises(ValueError, match="coupling.warning_threshold"):
        AnalysisConfig.from_file(path)


def test_analysis_emits_configured_coupling_finding(tmp_path):
    from repomind.api import analyze_repository

    (tmp_path / "a.py").write_text("import b\n", encoding="utf-8")
    (tmp_path / "b.py").write_text("value = 1\n", encoding="utf-8")
    (tmp_path / "repomind.json").write_text(
        '{"coupling": {"warning_threshold": 1}}', encoding="utf-8"
    )

    result = analyze_repository(tmp_path)
    findings = [item for item in result.findings if item.rule_id == "COUPLING001"]
    assert {item.file_path for item in findings} == {"a.py", "b.py"}


def test_loads_and_validates_module_size_threshold(tmp_path):
    path = tmp_path / "repomind.json"
    path.write_text('{"size": {"warning_threshold_lines": 120}}', encoding="utf-8")
    config = AnalysisConfig.from_file(path)
    assert config.size_warning_threshold_lines == 120
    assert config.with_cli_patterns().size_warning_threshold_lines == 120

    path.write_text('{"size": {"warning_threshold_lines": 0}}', encoding="utf-8")
    with pytest.raises(ValueError, match="size.warning_threshold_lines"):
        AnalysisConfig.from_file(path)
    path.write_text('{"size": {"warning_threshold_lines": true}}', encoding="utf-8")
    with pytest.raises(ValueError, match="size.warning_threshold_lines"):
        AnalysisConfig.from_file(path)


def test_analysis_emits_configured_oversized_module_finding(tmp_path):
    from repomind.api import analyze_repository

    (tmp_path / "large.py").write_text("value = 1\n" * 12, encoding="utf-8")
    (tmp_path / "repomind.json").write_text(
        '{"size": {"warning_threshold_lines": 10}}', encoding="utf-8"
    )

    result = analyze_repository(tmp_path)
    findings = [item for item in result.findings if item.rule_id == "SIZE001"]
    assert len(findings) == 1
    assert findings[0].file_path == "large.py"


def test_loads_and_validates_graph_component_thresholds(tmp_path):
    path = tmp_path / "repomind.json"
    path.write_text(
        '{"graph": {"min_component_size": 5, "min_density": 0.65}}',
        encoding="utf-8",
    )
    config = AnalysisConfig.from_file(path)
    assert config.graph_min_component_size == 5
    assert config.graph_min_density == 0.65
    copied = config.with_cli_patterns()
    assert copied.graph_min_component_size == 5
    assert copied.graph_min_density == 0.65

    for payload in (
        '{"graph": {"min_component_size": 1}}',
        '{"graph": {"min_component_size": true}}',
        '{"graph": {"min_density": 0}}',
        '{"graph": {"min_density": 1.1}}',
        '{"graph": {"min_density": true}}',
    ):
        path.write_text(payload, encoding="utf-8")
        with pytest.raises(ValueError, match="graph."):
            AnalysisConfig.from_file(path)


def test_analysis_emits_dense_component_finding_from_config(tmp_path):
    from repomind.api import analyze_repository

    (tmp_path / "a.py").write_text("import b\nimport c\n", encoding="utf-8")
    (tmp_path / "b.py").write_text("import a\nimport c\n", encoding="utf-8")
    (tmp_path / "c.py").write_text("import a\nimport b\n", encoding="utf-8")
    (tmp_path / "repomind.json").write_text(
        '{"graph": {"min_component_size": 3, "min_density": 0.9}}',
        encoding="utf-8",
    )

    result = analyze_repository(tmp_path)
    findings = [item for item in result.findings if item.rule_id == "GRAPH001"]
    assert len(findings) == 1
    assert "density 100%" in findings[0].message


def test_loads_and_validates_decomposition_thresholds(tmp_path):
    path = tmp_path / "repomind.json"
    path.write_text(
        '{"decomposition": {"min_lines": 180, "min_top_level_symbols": 5, "min_complexity": 17}}',
        encoding="utf-8",
    )
    config = AnalysisConfig.from_file(path)
    assert config.decomposition_min_lines == 180
    assert config.decomposition_min_top_level_symbols == 5
    assert config.decomposition_min_complexity == 17
    copied = config.with_cli_patterns()
    assert copied.decomposition_min_lines == 180
    assert copied.decomposition_min_top_level_symbols == 5
    assert copied.decomposition_min_complexity == 17

    for payload in (
        '{"decomposition": {"min_lines": 0}}',
        '{"decomposition": {"min_top_level_symbols": true}}',
        '{"decomposition": {"min_complexity": -1}}',
        '{"decomposition": []}',
    ):
        path.write_text(payload, encoding="utf-8")
        with pytest.raises(ValueError, match="decomposition"):
            AnalysisConfig.from_file(path)


def test_analysis_emits_module_decomposition_candidate(tmp_path):
    from repomind.api import analyze_repository

    source = []
    for function_name in ("first", "second"):
        source.append(f"def {function_name}(value):")
        for index in range(12):
            source.extend([f"    if value == {index}:", "        value += 1"])
        source.extend(["    return value", ""])
    source.extend(["class First:", "    pass", "", "class Second:", "    pass"])
    (tmp_path / "module.py").write_text("\n".join(source) + "\n" * 5, encoding="utf-8")
    (tmp_path / "repomind.json").write_text(
        '{"decomposition": {"min_lines": 10, "min_top_level_symbols": 4, "min_complexity": 10}}',
        encoding="utf-8",
    )

    result = analyze_repository(tmp_path)
    findings = [item for item in result.findings if item.rule_id == "MOD001"]
    assert len(findings) == 1
    assert findings[0].file_path == "module.py"


def test_config_loader_rejects_non_object_and_invalid_sections():
    from repomind.domain.config_loader import parse_config_data

    with pytest.raises(ValueError, match="JSON object"):
        parse_config_data([])
    with pytest.raises(ValueError, match="JSON objects"):
        parse_config_data({"scan": []})


def test_config_loader_rejects_invalid_scan_and_architecture_values():
    from repomind.domain.config_loader import parse_config_data

    for payload in (
        {"scan": {"include": "src/*.py"}},
        {"scan": {"excluded_dirs": [""]}},
        {"architecture": {"layers": []}},
        {"architecture": {"layers": ["domain", "domain"]}},
    ):
        with pytest.raises(ValueError):
            parse_config_data(payload)


def test_config_loader_rejects_invalid_threshold_types():
    from repomind.domain.config_loader import parse_config_data

    for payload in (
        {"complexity": {"warning_threshold": True}},
        {"scan": {"max_source_file_bytes": 0}},
        {"coupling": {"warning_threshold": False}},
        {"size": {"warning_threshold_lines": -1}},
        {"decomposition": {"min_lines": False}},
    ):
        with pytest.raises(ValueError):
            parse_config_data(payload)


def test_from_file_wraps_missing_and_malformed_config_errors(tmp_path):
    missing = tmp_path / "missing.json"
    with pytest.raises(ValueError, match="Invalid RepoMind config"):
        AnalysisConfig.from_file(missing)

    malformed = tmp_path / "malformed.json"
    malformed.write_text("{not-json", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid RepoMind config"):
        AnalysisConfig.from_file(malformed)


def test_public_api_explicit_config_overrides_repository_config(tmp_path):
    from repomind.api import analyze_repository

    (tmp_path / "included.py").write_text("pass\n", encoding="utf-8")
    (tmp_path / "ignored.py").write_text("pass\n", encoding="utf-8")
    (tmp_path / "repomind.json").write_text(
        '{"scan": {"include": ["ignored.py"]}}', encoding="utf-8"
    )

    result = analyze_repository(
        tmp_path, AnalysisConfig(include_patterns=("included.py",))
    )

    assert [item.path.as_posix() for item in result.files] == ["included.py"]


def test_public_api_rejects_invalid_config_type_before_analysis(tmp_path):
    from repomind.api import analyze_repository

    with pytest.raises(TypeError, match="config must be an AnalysisConfig"):
        analyze_repository(tmp_path, config={"scan": {}})


def test_public_api_reports_missing_and_non_directory_roots(tmp_path):
    from repomind.api import analyze_repository

    with pytest.raises(FileNotFoundError, match="does not exist"):
        analyze_repository(tmp_path / "missing")

    file_path = tmp_path / "source.py"
    file_path.write_text("pass\n", encoding="utf-8")
    with pytest.raises(NotADirectoryError, match="not a directory"):
        analyze_repository(file_path)
