# RepoMind 0.8.0 — Code Complexity Analyzer Design

## Intent
Add a lightweight, local-first analyzer that identifies Python functions and methods with high cyclomatic complexity, helping developers find code that may be difficult to test and maintain.

## Goals
- Calculate cyclomatic complexity from Python AST without executing repository code.
- Analyze synchronous and asynchronous functions and methods.
- Report source file, qualified function name, start/end lines, and complexity score.
- Keep analysis deterministic and dependency-free.
- Include complexity results in CLI JSON and Markdown reports.

## Non-goals
- No automatic refactoring or code rewriting.
- No third-party complexity-analysis dependency.
- No changes to existing architecture-rule behavior.
- No broader maintainability estimate beyond this explicit metric.

## Approaches
1. **Line-count / branch-count heuristic:** simpler, but line count is a weak proxy and can miss decision paths.
2. **Cyclomatic complexity using AST (selected):** accurate, explainable, dependency-free, and aligned with RepoMind's existing AST architecture.
3. **External analysis library:** broader possibilities, but adds installation and versioning overhead contrary to the lightweight design.

## Metric definition
Each function or method starts at complexity 1. Add 1 for each decision point in that function: `if`, `for`, `async for`, `while`, each `except` handler, each additional `case` arm in a `match`, conditional expressions, and boolean `and` / `or` operands beyond the first. Nested function and class bodies are measured independently and are not charged to their enclosing function. Module-level complexity is not reported.

## Reporting and thresholds
- Store each result as an immutable domain record: file path, qualified name, start line, end line, and score.
- Default labels: low 1–5, moderate 6–10, high 11–20, very high 21+.
- Labels are descriptive; numeric score is authoritative.
- Show totals and per-function results in JSON and Markdown.

## Constraints
- Python >= 3.10.
- Standard library only; use `ast`.
- Preserve existing public CLI behavior and report sections.
- Version becomes 0.8.0 only after tests pass.

## Acceptance criteria
- Tests cover decision nodes, boolean operators, nested functions, async functions, match cases, and simple functions.
- Complexity output is deterministic and sorted by file and source position.
- CLI JSON and Markdown include complexity data.
- Full test suite passes; `git diff --check` passes; local self-analysis completes.
