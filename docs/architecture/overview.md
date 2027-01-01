# Architecture overview

RepoMind uses a layered architecture:

- Domain: framework-independent data models, rule definitions, severity vocabulary, serialization contracts, and validated configuration. JSON configuration loading is isolated in `domain.config_loader`, while `domain.config` owns the immutable `AnalysisConfig` model.
- Analysis: deterministic rules and calculations over domain data. Python dependency resolution and cycle detection are separate modules with focused responsibilities.
- Application: coordinates analysis workflows through ports.
- Infrastructure: filesystem access and language-specific adapters.
- Reporting: format-specific presentation built from a shared report context.
- CLI: command-line input and presentation.

`repomind.api` is the outer composition root: it wires the default infrastructure adapters into the application ports. The application pipeline itself depends only on protocols and domain/analysis contracts. The historical `application.use_cases.analyze_repository` import path remains as a compatibility facade.

The analysis.dependencies module remains a compatibility facade; new application code imports analysis.dependency_resolver and analysis.cycle_detection directly.

The first workflow is read-only. The CLI receives a path, the application invokes
the scanner, the scanner creates domain objects, and the CLI presents a summary.
Dependencies point inward: application workflows may use analysis and domain contracts; infrastructure, reporting, and CLI are outer adapters. The domain layer never depends on filesystem, reporting, or command-line details.
