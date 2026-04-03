"""Rank repository files by relevance to a focus prompt."""

from __future__ import annotations

import re
from dataclasses import dataclass

from talking_heads.analyzer.repo_reader import FileInfo


@dataclass
class ScoredFile:
    """A file with its computed relevance score."""

    file: FileInfo
    score: float


class RelevanceFilter:
    """Score and rank files against a natural-language focus prompt.

    Uses keyword-based TF scoring: extract meaningful terms from the prompt,
    then score each file by how many of those terms appear (weighted by
    location — filename matches count more than content matches).
    """

    # Words too common to be useful signals
    STOP_WORDS: frozenset[str] = frozenset({
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "shall", "can", "need", "must",
        "and", "or", "but", "nor", "not", "so", "yet",
        "in", "on", "at", "to", "for", "of", "with", "by", "from", "as",
        "into", "through", "during", "before", "after", "above", "below",
        "between", "out", "off", "over", "under", "again", "further",
        "then", "once", "here", "there", "when", "where", "why", "how",
        "all", "each", "every", "both", "few", "more", "most", "other",
        "some", "such", "no", "only", "own", "same", "than", "too", "very",
        "just", "about", "also", "it", "its", "this", "that", "these", "those",
        "i", "me", "my", "we", "our", "you", "your", "he", "him", "his",
        "she", "her", "they", "them", "their", "what", "which", "who", "whom",
        "explain", "describe", "show", "tell", "work", "works", "code",
        "file", "files", "function", "class", "method",
    })

    # Filename match is worth more than a content match
    FILENAME_WEIGHT = 5.0
    PATH_WEIGHT = 3.0
    CONTENT_WEIGHT = 1.0

    def __init__(self, prompt: str) -> None:
        self.prompt = prompt
        self.terms = self._extract_terms(prompt)

    def _extract_terms(self, text: str) -> list[str]:
        """Extract meaningful lowercase terms from text."""
        # Split on non-alphanumeric, keeping underscores (preserve case for camelCase)
        tokens = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", text)
        # Also split camelCase and snake_case into sub-tokens
        expanded: list[str] = []
        for token in tokens:
            # Split snake_case
            parts = token.split("_")
            for part in parts:
                # Split camelCase (before lowercasing)
                sub = re.findall(r"[a-z]+|[A-Z][a-z]*", part)
                expanded.extend(s.lower() for s in sub)
            expanded.append(token.lower())  # keep the original too

        return [t for t in expanded if len(t) > 1 and t not in self.STOP_WORDS]

    def score_file(self, file: FileInfo) -> float:
        """Compute a relevance score for a single file."""
        if not self.terms:
            return 0.0

        score = 0.0
        filename = file.path.rsplit("/", 1)[-1].lower()
        path_lower = file.path.lower()
        content_lower = file.content.lower()

        for term in self.terms:
            if term in filename:
                score += self.FILENAME_WEIGHT
            elif term in path_lower:
                score += self.PATH_WEIGHT

            # Count content occurrences (capped to avoid huge files dominating)
            count = content_lower.count(term)
            score += min(count, 20) * self.CONTENT_WEIGHT

        # Normalize by number of terms so score is comparable across prompts
        return score / len(self.terms)

    def rank(self, files: list[FileInfo], top_n: int | None = None) -> list[ScoredFile]:
        """Score all files and return them ranked by relevance (descending).

        Args:
            files: List of files to rank.
            top_n: If set, return only the top N files.
        """
        scored = [ScoredFile(file=f, score=self.score_file(f)) for f in files]
        scored.sort(key=lambda s: s.score, reverse=True)

        if top_n is not None:
            scored = scored[:top_n]

        return scored
