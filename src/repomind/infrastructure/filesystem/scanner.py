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
        if path.is_symlink() or not path.is_file():
            continue
        relative = path.relative_to(repository)
        if any(part in excluded for part in relative.parts[:-1]):
            continue
        if include_patterns and not any(_matches_glob(relative.as_posix(), pattern) for pattern in include_patterns):
            continue
        if any(_matches_glob(relative.as_posix(), pattern) for pattern in exclude_patterns):
            continue
        language = LANGUAGE_BY_SUFFIX.get(path.suffix.lower())
        if language is None:
            continue
        try:
            if path.stat().st_size > max_source_file_bytes:
                continue
            if language == "python":
                try:
                    with tokenize.open(path) as stream:
                        content = stream.read()
                except (UnicodeDecodeError, OSError, SyntaxError):
                    # Keep it in the inventory so the parser emits one PY001.
                    result.files.append(SourceFile(relative, language, 0))
                    continue
            else:
                content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        result.files.append(SourceFile(
            path=relative, language=language, line_count=len(content.splitlines()),
            source_text=content if language == "python" else None,
        ))
    return result
