# ADR 0002: Versioned analysis configuration and single-pass Python ingestion

- Status: Accepted
- Date: 2027-01-01

## Context

Analysis options were spread across scanner defaults, the application orchestrator, and individual rules. Python source was read and parsed independently by import, symbol, and complexity analyzers, which duplicated I/O and produced inconsistent error handling.

## Decision

1. Use a versioned `repomind.json` configuration (`config_version: 1`) with defaults for scan exclusions, include/exclude globs, maximum source size, architecture layers, and complexity thresholds. Legacy architecture-only files remain valid.
2. Decode Python source with `tokenize.open` so PEP 263 encoding cookies are honored. The scanner retains decoded text and the application parser creates one `ParsedPythonModule` and AST per file per analysis run.
3. Import, symbol, and complexity analyzers consume the shared parsed module. `PY001` and `PY002` are emitted by the ingestion boundary.
4. Application workflows depend on scanner and Python-analyzer protocols. `repomind.api` is the composition root for default filesystem and AST adapters; the historical use-case import path remains a compatibility facade.

## Consequences

Configuration is explicit and validated. Existing `analyze_repository(root)` callers continue to work. Python source is opened once and parsed once per analysis. New adapters can be injected into the application pipeline for tests or alternate environments. The scanner's `SourceFile.source_text` is internal analysis data and is omitted from repr, equality, and report serialization.

## Alternatives considered

- Keep per-analyzer file reads: rejected because it duplicates work and produces inconsistent diagnostics.
- Add options to every function independently: rejected because it spreads configuration policy across layers.
- Make the application import concrete adapters: rejected in favor of ports and an explicit composition root.
