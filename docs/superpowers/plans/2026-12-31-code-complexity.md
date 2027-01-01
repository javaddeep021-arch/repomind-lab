# Code Complexity Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add deterministic AST-based cyclomatic complexity analysis for Python functions and methods, exposed in analysis results, JSON, and Markdown.

**Architecture:** Add an immutable domain record and a focused Python AST analyzer. The repository use case collects its results; existing CLI and Markdown reporting surfaces expose the same records without executing source code.

**Tech Stack:** Python >=3.10, standard-library `ast`, pytest.

**Spec:** `docs/superpowers/specs/2026-12-31-code-complexity-design.md`

## Global Constraints
- Python >=3.10; standard-library `ast`; no runtime dependencies.
- Never execute analyzed source code.
- Analyze sync and async functions/methods; each starts at 1.
- Add one for each `if`, `for`, `async for`, `while`, `except`, conditional expression, and each additional `match` case arm.
- Add one for each boolean `and`/`or` operand after the first.
- Measure nested function/class method bodies independently, not against enclosing functions.
- Labels: low 1–5, moderate 6–10, high 11–20, very high 21+.
- Preserve existing CLI behavior/report sections; bump version to 0.8.0 only after tests pass.

## Review Focus
- Invalid syntax, unreadable text, and non-Python files are skipped consistently with existing AST analyzers; test in Task 2.
- Nested function decisions do not affect outer scores; test in Task 2.
- Three-operand boolean chains add exactly two; test in Task 2.
- Async functions and async-for are measured; test in Task 2.
- Empty repositories and files without functions render stable zero-complexity output; test in Task 4.

---

### Task 1: Domain Model

**Files:** Modify `src/repomind/domain/models.py`; test `tests/unit/test_domain_models.py`.

**Interfaces:** Add frozen `FunctionComplexity(name: str, file_path: str, line: int, end_line: int, score: int)`; add `AnalysisResult.complexity: list[FunctionComplexity]` with an empty-list default.

- [ ] Write test for all fields, immutability, and empty default.
- [ ] Run `pytest tests/unit/test_domain_models.py -q`; expect failure.
- [ ] Implement record and result field beside existing models.
- [ ] Re-run focused test; expect PASS.
- [ ] Commit: `git add src/repomind/domain/models.py tests/unit/test_domain_models.py && git commit -m "add function complexity domain model"`.

### Task 2: AST Analyzer

**Files:** Create `src/repomind/infrastructure/python_ast/complexity_analyzer.py`; create `tests/unit/test_complexity_analyzer.py`.

**Interfaces:** `analyze_python_complexity(root: Path, files: list[SourceFile]) -> list[FunctionComplexity]`. Return sorted by `(file_path, line, name)`; qualify nested names with dot-separated enclosing class/function names.

- [ ] Test baseline score 1 and a function with one each of if/for/while/except/conditional expression scoring 6.
- [ ] Run `pytest tests/unit/test_complexity_analyzer.py -q`; expect import/attribute failures.
- [ ] Implement AST visitor using the exact constructs in the spec.
- [ ] Test boolean chains (`a and b and c` adds 2) and three match arms (adds 2).
- [ ] Test nested function score isolation, async function and async-for handling, and class method qualification.
- [ ] Test invalid syntax, unreadable files, and non-Python files are skipped.
- [ ] Run focused analyzer tests; expect PASS.
- [ ] Commit: `git add src/repomind/infrastructure/python_ast/complexity_analyzer.py tests/unit/test_complexity_analyzer.py && git commit -m "analyze Python function complexity"`.

### Task 3: Repository Integration

**Files:** Modify `src/repomind/application/use_cases/analyze_repository.py`; test `tests/unit/test_cli.py`.

**Interfaces:** Consume Task 2 analyzer and populate `AnalysisResult.complexity` for every repository analysis.

- [ ] Add integration test with a straight-line function and a branching function; assert both records and scores.
- [ ] Run `pytest tests/unit/test_cli.py -q`; expect the new complexity assertion to fail.
- [ ] Integrate `analyze_python_complexity(root, result.files)` into the use case.
- [ ] Re-run targeted tests; expect PASS.
- [ ] Commit: `git add src/repomind/application/use_cases/analyze_repository.py tests/unit/test_cli.py && git commit -m "integrate complexity analysis into repository scan"`.

### Task 4: JSON and Markdown Reports

**Files:** Modify `src/repomind/cli/main.py`, `src/repomind/reporting/markdown.py`, `tests/unit/test_cli.py`, and `tests/unit/test_markdown_report.py`.

**Interfaces:** JSON adds `complexity_count` and `complexity`; each record has `name`, `file_path`, `line`, `end_line`, `score`, and `level`. Markdown adds `## Function complexity`, a total, and a deterministic table.

- [ ] Add failing JSON tests for record/score/level and empty count/list.
- [ ] Add failing Markdown tests for section, summary, sorted rows, and empty state.
- [ ] Run `pytest tests/unit/test_cli.py tests/unit/test_markdown_report.py -q`; expect failures.
- [ ] Implement deterministic serialization/rendering and exact level thresholds: low 1–5, moderate 6–10, high 11–20, very high 21+.
- [ ] Run focused reporting tests; expect PASS.
- [ ] Commit: `git add src/repomind/cli/main.py src/repomind/reporting/markdown.py tests/unit/test_cli.py tests/unit/test_markdown_report.py && git commit -m "report function complexity in JSON and Markdown"`.

### Task 5: Verification and Release

**Files:** Modify `pyproject.toml` and `README.md`.

- [ ] Run `source .venv/bin/activate && pytest -q`; all tests must pass.
- [ ] Run `git diff --check`; expect no whitespace errors.
- [ ] Run `repomind analyze . --json`; verify valid JSON and complexity records.
- [ ] Document the feature and report fields; change version 0.7.1 to 0.8.0 only after checks pass.
- [ ] Re-run `pytest -q && git diff --check`; expect all green.
- [ ] Commit: `git add pyproject.toml README.md && git commit -m "release RepoMind 0.8.0"`.
- [ ] Inspect `git status --short --branch` and `git log -5 --oneline`; confirm clean tree before any push.
