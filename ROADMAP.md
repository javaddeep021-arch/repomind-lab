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

- [ ] Parse Python files with the standard-library AST.
- [ ] Extract modules, classes, functions, and imports.
- [ ] Identify import relationships and likely circular dependencies.
- [ ] Add deterministic JSON schema documentation.

## Milestone 0.3 — Architecture checks

- [ ] Add configurable architecture rules.
- [ ] Detect dependency direction violations.
- [ ] Report oversized modules and highly connected components.
- [ ] Include file and line references in findings.

## Milestone 0.4 — Reports and usability

- [ ] Generate Markdown reports.
- [ ] Add include/exclude patterns.
- [ ] Add baseline comparison.
- [ ] Document performance and supported-language limits.

## Later exploration

- Optional Git history analysis.
- Optional web dashboard.
- Plugin interface for language analyzers.

Advanced features should remain optional. The default analysis should stay local and read-only.
