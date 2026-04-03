"""High-level API for analyzing a repository."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from talking_heads.analyzer.extractor import ContextExtractor
from talking_heads.analyzer.relevance import RelevanceFilter
from talking_heads.analyzer.repo_reader import RepoReader
from talking_heads.config import AnalyzerConfig


@dataclass
class AnalysisResult:
    """The output of analyzing a repository."""

    context: str  # formatted code context for the script generator
    file_tree: str  # indented tree of all files in the repo
    file_count: int  # total files read
    included_count: int  # files included in the context
    total_chars: int  # characters in the context


def analyze_repo(
    repo_path: str | Path,
    prompt: str,
    config: AnalyzerConfig | None = None,
) -> AnalysisResult:
    """Analyze a repository and extract context relevant to a prompt.

    This is the main entry point for the analyzer module.

    Args:
        repo_path: Path to the git repository.
        prompt: Natural-language description of the topic to focus on.
        config: Optional analyzer configuration (uses defaults if not provided).
    """
    if config is None:
        config = AnalyzerConfig()

    reader = RepoReader(
        repo_path,
        max_file_size=config.max_file_size,
        max_files=config.max_files,
        binary_extensions=config.binary_extensions,
    )

    files = reader.read_files()
    file_tree = reader.get_tree(files)

    relevance = RelevanceFilter(prompt)
    ranked = relevance.rank(files)

    extractor = ContextExtractor(budget=config.context_budget)
    chunks = extractor.extract(ranked)
    context = extractor.format_context(chunks)

    return AnalysisResult(
        context=context,
        file_tree=file_tree,
        file_count=len(files),
        included_count=len(chunks),
        total_chars=len(context),
    )
