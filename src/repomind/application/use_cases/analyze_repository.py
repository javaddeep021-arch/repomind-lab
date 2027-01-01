"""Backward-compatible import path for the public RepoMind analysis API."""

from repomind.api import analyze_repository

__all__ = ["analyze_repository"]
