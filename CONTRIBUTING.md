# Contributing to RepoMind

Thanks for considering a contribution.

## Development setup

1. Use Python 3.10 or newer.
2. Create and activate a virtual environment.
3. Install development dependencies with `python -m pip install -e ".[dev]"`.
4. Run the test suite with `python -m pytest`.

## Contribution guidelines

- Keep the core local-first and read-only.
- Add tests for new behavior and bug fixes.
- Keep domain models independent of filesystem and CLI details.
- Avoid adding runtime dependencies unless there is a clear need.
- Update the README or architecture documentation when behavior changes.

## Pull requests

Describe the problem, summarize the change, and include test results. Do not include private source code, credentials, access tokens, or personal data in issues or pull requests.
