import subprocess

import pytest

from repomind.infrastructure.git_history import analyze_git_history


def _git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def test_git_history_reports_commits_and_file_churn(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.name", "RepoMind Test")
    _git(tmp_path, "config", "user.email", "test@example.invalid")
    (tmp_path / "sample.py").write_text("one\ntwo\n", encoding="utf-8")
    _git(tmp_path, "add", "sample.py")
    _git(tmp_path, "commit", "-qm", "initial")
    (tmp_path / "sample.py").write_text("one\ntwo\nthree\n", encoding="utf-8")
    _git(tmp_path, "add", "sample.py")
    _git(tmp_path, "commit", "-qm", "add line")
    (tmp_path / "other.py").write_text("pass\n", encoding="utf-8")
    _git(tmp_path, "add", "other.py")
    _git(tmp_path, "commit", "-qm", "add other")

    summary = analyze_git_history(tmp_path, since_days=3650)

    assert summary.commit_count == 3
    assert summary.files_changed == 2
    assert summary.additions == 4
    assert summary.deletions == 0
    assert summary.hotspots[0].path == "sample.py"
    assert summary.hotspots[0].commits == 2
    assert summary.hotspots[0].changed_lines == 3


def test_git_history_rejects_invalid_window_and_non_repository(tmp_path):
    with pytest.raises(ValueError, match="positive integer"):
        analyze_git_history(tmp_path, since_days=0)
    with pytest.raises(ValueError, match="Could not read Git history"):
        analyze_git_history(tmp_path)


def test_git_history_excludes_binary_line_counts(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.name", "RepoMind Test")
    _git(tmp_path, "config", "user.email", "test@example.invalid")
    (tmp_path / "asset.bin").write_bytes(b"\x00\x01\x02")
    _git(tmp_path, "add", "asset.bin")
    _git(tmp_path, "commit", "-qm", "binary asset")

    summary = analyze_git_history(tmp_path, since_days=3650)
    assert summary.commit_count == 1
    assert summary.files_changed == 0
    assert summary.additions == summary.deletions == 0
