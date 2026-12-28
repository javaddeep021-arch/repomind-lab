# RepoMind

A lightweight, local-first tool for inspecting source-code repositories. It discovers source files, identifies languages, counts lines, and extracts Python import dependencies.

## Status: 0.1.0 — early development

Implemented:
- Source-file discovery with configurable excluded directories.
- Language identification and line counting.
- Python import extraction using the standard-library AST parser.
- Syntax-error findings with file and line information.
- Text and JSON command-line reports.
- Unit tests for scanning, import extraction, and safe analysis.

Planned:
- Resolve imports to internal repository modules.
- Build dependency graphs and detect circular imports.
- Add configurable architecture rules.
- Generate Markdown reports and optional Git history insights.

## Requirements

Python 3.10 or newer.

## Setup

    python3 -m venv .venv
    . .venv/bin/activate
    python -m pip install -e ".[dev]"

## Usage

    repomind analyze .
    repomind analyze . --json

The JSON report includes discovered files, Python imports, and findings.

## Tests

    python -m pytest

## Principles

- Local-first: source code stays on the user's machine.
- Read-only: analysis does not modify scanned repositories.
- Safe parsing: Python source is parsed, never imported or executed.
- Small core: no runtime third-party dependencies.
- Testable: filesystem and analysis behavior are covered by unit tests.
