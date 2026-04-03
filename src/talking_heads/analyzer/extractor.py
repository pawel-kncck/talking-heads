"""Extract context from ranked files within a character budget."""

from __future__ import annotations

from dataclasses import dataclass

from talking_heads.analyzer.relevance import ScoredFile


@dataclass
class ContextChunk:
    """A chunk of code context ready to be included in a prompt."""

    path: str
    content: str
    score: float


class ContextExtractor:
    """Build a context payload from ranked files that fits within a budget.

    Iterates through files in relevance order, including as much content
    as possible without exceeding the character budget.
    """

    def __init__(self, budget: int = 80_000) -> None:
        self.budget = budget

    def extract(self, ranked_files: list[ScoredFile]) -> list[ContextChunk]:
        """Select files and build context chunks within the budget.

        Files are included in relevance order. If a file doesn't fit in full,
        it is truncated to fill the remaining budget.
        """
        chunks: list[ContextChunk] = []
        remaining = self.budget

        for scored in ranked_files:
            if remaining <= 0:
                break
            if scored.score <= 0:
                break

            content = scored.file.content
            if len(content) > remaining:
                # Truncate at a line boundary
                content = self._truncate_at_line(content, remaining)
                if not content:
                    continue

            chunks.append(ContextChunk(
                path=scored.file.path,
                content=content,
                score=scored.score,
            ))
            remaining -= len(content)

        return chunks

    def _truncate_at_line(self, content: str, max_chars: int) -> str:
        """Truncate content to fit within max_chars at a line boundary."""
        if max_chars <= 0:
            return ""
        truncated = content[:max_chars]
        # Cut at the last newline so we don't break mid-line
        last_newline = truncated.rfind("\n")
        if last_newline > 0:
            return truncated[:last_newline + 1]
        return truncated

    def format_context(self, chunks: list[ContextChunk]) -> str:
        """Format extracted chunks into a single string for the script generator."""
        sections: list[str] = []
        for chunk in chunks:
            sections.append(f"=== {chunk.path} ===\n{chunk.content}")
        return "\n\n".join(sections)
