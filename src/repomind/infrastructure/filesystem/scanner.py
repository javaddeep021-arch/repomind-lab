import tokenize
from fnmatch import fnmatchcase
from pathlib import Path

from repomind.domain.models import AnalysisResult, SourceFile

LANGUAGE_BY_SUFFIX = {
    ".py": "python", ".pyi": "python",
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript",
    ".ts": "typescript", ".tsx": "typescript",
    ".java": "java", ".kt": "kotlin", ".go": "go", ".rs": "rust",
    ".c": "c", ".h": "c", ".cpp": "cpp", ".hpp": "cpp",
    ".cs": "csharp", ".rb": "ruby", ".php": "php",
    ".swift": "swift", ".sh": "shell", ".bash": "shell", ".sql": "sql",
}

DEFAULT_EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env",
    "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", "node_modules", "dist", "build",
}

MAX_SOURCE_FILE_BYTES = 1_000_000


def _matches_glob(relative_path: str, pattern: str) -> bool:
    """Match repository-relative paths with recursive ``**/`` semantics."""
    candidates = {pattern}
    pending = [pattern]
    while pending:
        current = pending.pop()
        index = current.find("**/")
        if index < 0:
            continue
        for replacement in ("", "*/"):
            candidate = current[:index] + replacement + current[index + 3:]
            if candidate not in candidates:
                candidates.add(candidate)
                pending.append(candidate)
    return any(fnmatchcase(relative_path, candidate) for candidate in candidates)


def _is_included_path(
    relative: Path,
    excluded_dirs: set[str],
    include_patterns: tuple[str, ...],
    exclude_patterns: tuple[str, ...],
) -> bool:
    """Return whether a repository-relative path passes directory and glob filters."""
    if any(part in excluded_dirs for part in relative.parts[:-1]):
        return False
    candidate = relative.as_posix()
    if include_patterns and not any(
        _matches_glob(candidate, pattern) for pattern in include_patterns
    ):
        return False
    return not any(
        _matches_glob(candidate, pattern) for pattern in exclude_patterns
    )


def _read_source_file(
    path: Path, language: str, max_source_file_bytes: int,
) -> tuple[str | None, bool]:
    """Read a supported file; flag unreadable Python for parser diagnostics."""
    try:
        if path.stat().st_size > max_source_file_bytes:
            return None, False
        if language == "python":
            try:
                with tokenize.open(path) as stream:
                    return stream.read(), False
            except (UnicodeDecodeError, OSError, SyntaxError):
                return None, True
        return path.read_text(encoding="utf-8"), False
    except (UnicodeDecodeError, OSError):
        return None, False


def _source_file_for_path(
    path: Path,
    repository: Path,
    excluded_dirs: set[str],
    include_patterns: tuple[str, ...],
    exclude_patterns: tuple[str, ...],
    max_source_file_bytes: int,
) -> SourceFile | None:
    """Build a source-file record when a path passes all scan filters."""
    if path.is_symlink() or not path.is_file():
        return None
    relative = path.relative_to(repository)
    if not _is_included_path(relative, excluded_dirs, include_patterns, exclude_patterns):
        return None
    language = LANGUAGE_BY_SUFFIX.get(path.suffix.lower())
    if language is None:
        return None
    content, parser_should_report_error = _read_source_file(
        path, language, max_source_file_bytes
    )
    if parser_should_report_error:
        return SourceFile(relative, language, 0)
    if content is None:
        return None
    return SourceFile(
        path=relative,
        language=language,
        line_count=len(content.splitlines()),
        source_text=content if language == "python" else None,
    )


def scan_repository(root: str | Path, *, excluded_dirs: set[str] | None = None,
                    include_patterns: tuple[str, ...] = (), exclude_patterns: tuple[str, ...] = (),
                    max_source_file_bytes: int = MAX_SOURCE_FILE_BYTES) -> AnalysisResult:
    """Scan supported, reasonably sized source files without modifying the repository."""
    repository = Path(root).expanduser().resolve()
    if not repository.exists():
        raise FileNotFoundError(f"Repository path does not exist: {repository}")
    if not repository.is_dir():
        raise NotADirectoryError(f"Repository path is not a directory: {repository}")

    excluded = DEFAULT_EXCLUDED_DIRS if excluded_dirs is None else excluded_dirs
    result = AnalysisResult()
    for path in sorted(repository.rglob("*")):
        source_file = _source_file_for_path(
            path, repository, excluded, include_patterns, exclude_patterns,
            max_source_file_bytes,
        )
        if source_file is not None:
            result.files.append(source_file)
    return result
