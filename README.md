# RepoMind

A lightweight, local-first tool for inspecting source-code repositories. It discovers source files, identifies languages, counts lines, and extracts Python symbols, import dependencies, module-coupling metrics, and configurable architecture-rule violations.

## Status: 0.7.1 — Architecture Rules Engine hardening

Implemented:
- Source-file discovery with configurable excluded directories.
- Language identification and line counting.
- Python import extraction using the standard-library AST parser.
- Resolution of imports that point to modules inside the scanned repository.
- Circular dependency detection using strongly connected components.
- Extraction of Python classes, functions, async functions, and methods with source locations.
- Per-module fan-in and fan-out metrics based on unique internal Python dependencies.
- Configurable architecture dependency-direction checks. Invalid configuration is reported as a clear CLI error.
- Dependency graph export in Graphviz DOT format.
- Syntax-error findings with file and line information.
- Text, JSON, and Markdown command-line reports.
- Unit tests for scanning, imports, symbol extraction, dependency resolution, cycle detection, graph export, module metrics, architecture rules, and Markdown reporting.

## Architecture configuration

Create `repomind.json` in the repository root. The layer list is ordered from innermost to outermost. A layer may depend on itself or any earlier layer, but not on a later layer.

    {
      "architecture": {
        "layers": ["domain", "application", "infrastructure", "cli"]
      }
    }

RepoMind reports an `ARCH001` warning when an internal Python dependency points outward. Files that do not belong to a configured layer are ignored. If no `repomind.json` exists, architecture checks are disabled. `repomind.example.json` provides a starting template.

## Requirements

Python 3.10 or newer.

## Setup

    python3 -m venv .venv
    . .venv/bin/activate
    python -m pip install -e ".[dev]"

## Usage

Analyze a repository:

    repomind analyze .

Print a JSON report including symbols and module metrics:

    repomind analyze . --json

Write a Markdown report:

    repomind analyze . --markdown reports/analysis.md

Export the internal dependency graph:

    repomind analyze . --graph-dot reports/dependencies.dot

The DOT file can be rendered with Graphviz:

    dot -Tpng reports/dependencies.dot -o reports/dependencies.png

Python source is inspected with the standard-library AST parser. RepoMind never imports or executes scanned project code.

## Tests

    python -m pytest

## Principles

- Local-first: source code stays on the user's machine.
- Read-only analysis: scanned source files are never modified. Reports are written only to explicitly requested output paths.
- Safe parsing: Python source is parsed, never imported or executed.
- Small core: no runtime third-party dependencies.
- Testable: filesystem and analysis behavior are covered by unit tests.
