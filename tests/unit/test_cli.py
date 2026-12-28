import json

from repomind.cli.main import main


def test_cli_emits_json_report(tmp_path, monkeypatch, capsys):
    (tmp_path / "hello.py").write_text("print('hello')\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(tmp_path), "--json"])

    assert main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["file_count"] == 1
    assert report["total_lines"] == 1
    assert report["languages"] == {"python": 1}
    assert report["files"][0]["path"] == "hello.py"


def test_cli_returns_error_for_missing_directory(tmp_path, monkeypatch, capsys):
    missing = tmp_path / "does-not-exist"
    monkeypatch.setattr("sys.argv", ["repomind", "analyze", str(missing)])

    assert main() == 2
    assert "does not exist" in capsys.readouterr().out
