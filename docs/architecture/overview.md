# Architecture overview

RepoMind uses a layered architecture:

- Domain: framework-independent data models.
- Application: coordinates analysis workflows.
- Infrastructure: filesystem access and language-specific adapters.
- CLI: command-line input and presentation.

The first workflow is read-only. The CLI receives a path, the application invokes
the scanner, the scanner creates domain objects, and the CLI presents a summary.
Future analysis features should depend on domain models rather than coupling the
domain layer to filesystem or command-line details.
