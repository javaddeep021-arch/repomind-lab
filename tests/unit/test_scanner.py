from pathlib import Path

import pytest

from repomind.infrastructure.filesystem.scanner import scan_repository


def test_scans_supported_source_files_and_counts_lines(tmp_path: Path):
    (tmp_path / "main.py").write_text("print('hello')\n\n", encoding="utf-8")
    (tmp_path / "app.js").write_text("const x = 1;\n", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("not source\n", encoding="utf-8")
    result = scan_repository(tmp_path)
    assert [item.path.as_posix() for item in result.files] == ["app.js", "main.py"]
    by_path = {item.path.name: item for item in result.files}
    assert by_path["main.py"].language == "python"
    assert by_path["main.py"].line_count == 2
    assert by_path["app.js"].language == "javascript"


def test_ignores_default_excluded_directories(tmp_path: Path):
    excluded = tmp_path / ".venv"
    excluded.mkdir()
    (excluded / "hidden.py").write_text("pass\n", encoding="utf-8")
    (tmp_path / "visible.py").write_text("pass\n", encoding="utf-8")
    result = scan_repository(tmp_path)
    assert [item.path.as_posix() for item in result.files] == ["visible.py"]


def test_custom_exclusions_replace_defaults(tmp_path: Path):
    vendor = tmp_path / "vendor"
    vendor.mkdir()
    (vendor / "lib.py").write_text("pass\n", encoding="utf-8")
    assert scan_repository(tmp_path, excluded_dirs={"vendor"}).files == []


def test_missing_path_raises_file_not_found(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        scan_repository(tmp_path / "missing")


def test_file_path_raises_not_a_directory(tmp_path: Path):
    file_path = tmp_path / "file.py"
    file_path.write_text("pass\n", encoding="utf-8")
    with pytest.raises(NotADirectoryError):
        scan_repository(file_path)


def test_skips_symlinked_source_files(tmp_path: Path):
    outside_file = tmp_path.parent / "outside.py"
    outside_file.write_text("secret = True\n", encoding="utf-8")
    (tmp_path / "linked.py").symlink_to(outside_file)
    assert scan_repository(tmp_path).files == []


def test_skips_oversized_source_files(tmp_path: Path):
    from repomind.infrastructure.filesystem.scanner import MAX_SOURCE_FILE_BYTES

    large_file = tmp_path / "large.py"
    large_file.write_bytes(b"x" * (MAX_SOURCE_FILE_BYTES + 1))
    assert scan_repository(tmp_path).files == []


def test_include_and_exclude_globs_are_applied_deterministically(tmp_path: Path):
    source = tmp_path / "src"
    source.mkdir()
    (source / "app.py").write_text("pass\n", encoding="utf-8")
    (source / "generated.py").write_text("pass\n", encoding="utf-8")
    (tmp_path / "other.py").write_text("pass\n", encoding="utf-8")
    result = scan_repository(tmp_path, include_patterns=("src/*.py",),
                             exclude_patterns=("src/generated.py",))
    assert [item.path.as_posix() for item in result.files] == ["src/app.py"]


def test_recursive_glob_matches_zero_or_many_directory_levels(tmp_path: Path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "root.py").write_text("pass\\n", encoding="utf-8")
    deep = tmp_path / "src" / "pkg" / "sub"
    deep.mkdir(parents=True)
    (deep / "module.py").write_text("pass\\n", encoding="utf-8")
    (deep / "generated.py").write_text("pass\\n", encoding="utf-8")

    result = scan_repository(
        tmp_path,
        include_patterns=("src/**/*.py",),
        exclude_patterns=("src/**/generated.py",),
    )

    assert [item.path.as_posix() for item in result.files] == [
        "src/pkg/sub/module.py", "src/root.py"
    ]
