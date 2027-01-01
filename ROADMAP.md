# RepoMind roadmap

This roadmap is provisional and will be refined as the project is tested on real repositories.

## Milestone 0.1 — Repository inventory

- [x] Scan supported source files.
- [x] Detect languages by extension.
- [x] Count source lines.
- [x] Exclude common generated and dependency directories.
- [x] Provide human-readable and JSON CLI output.
- [x] Add unit tests and local package metadata.

## Milestone 0.2 — Code structure insights

- [x] Parse Python files with the standard-library AST.
- [x] Extract classes, functions, and methods as structured symbols.
- [x] Extract imports and resolve internal import relationships.
- [x] Identify circular dependencies.
- [x] Add deterministic JSON dependency graph output.

## Milestone 0.3 — Architecture checks

- [x] Detect circular dependency components.
- [x] Calculate per-module fan-in and fan-out from unique internal dependencies.
- [x] Add configurable architecture boundary rules.
- [x] Detect dependency direction violations.
- [x] Report highly coupled modules using configurable fan-in/fan-out thresholds.
- [x] Report oversized source modules with a configurable line-count threshold.
- [x] Report dense strongly connected components using configurable size and edge-density thresholds.
- [x] Include file and line references in syntax findings.

## Milestone 0.4 — Reports and usability

- [x] Generate Markdown reports.
- [x] Export dependency graphs as Graphviz DOT.
- [x] Add include/exclude patterns.
- [x] Add baseline comparison.
- [x] Document performance and supported-language limits.

## Milestone 0.5 — Analysis contracts and reliability

- [x] Introduce application ports and a default adapter composition root.
- [x] Separate raw imports, resolved dependencies, and unresolved local imports.
- [x] Add a versioned JSON serialization contract.
- [x] Add a rule registry, severity vocabulary, and distinct cycle rule ID.
- [x] Harden src-layout, namespace-package, duplicate-module, and relative-import resolution.
- [x] Add shared report context and lazy format renderers.
- [x] Add CI matrix, integration coverage, and a core coverage gate.

## Later exploration

- [x] Optional Git history churn analysis.
- [x] Optional local quality-history snapshots and run-to-run trend comparisons.
- [ ] Optional web dashboard.
- [ ] Plugin interface for language analyzers.

Advanced features should remain optional. The default analysis should stay local and read-only.
