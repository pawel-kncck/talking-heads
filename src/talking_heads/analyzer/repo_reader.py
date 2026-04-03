"""Read and walk a code repository, respecting .gitignore rules."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pathspec


@dataclass
class FileInfo:
    """Metadata and content for a single repository file."""

    path: str  # relative to repo root
    content: str
    size: int  # bytes
    extension: str
    line_count: int


class RepoReader:
    """Walk a repository and read text files, respecting .gitignore."""

    def __init__(
        self,
        repo_path: str | Path,
        *,
        max_file_size: int = 100_000,
        max_files: int = 500,
        binary_extensions: frozenset[str] | None = None,
    ) -> None:
        self.repo_path = Path(repo_path).resolve()
        if not self.repo_path.is_dir():
            raise ValueError(f"Repository path does not exist: {self.repo_path}")

        self.max_file_size = max_file_size
        self.max_files = max_files
        self.binary_extensions = binary_extensions or frozenset()
        self._gitignore_spec = self._load_gitignore()

    def _load_gitignore(self) -> pathspec.PathSpec:
        """Parse .gitignore patterns from the repo root."""
        gitignore_path = self.repo_path / ".gitignore"
        patterns = [".git"]  # always ignore .git directory
        if gitignore_path.is_file():
            patterns.extend(gitignore_path.read_text().splitlines())
        return pathspec.PathSpec.from_lines("gitignore", patterns)

    def _should_skip(self, rel_path: str, file_path: Path) -> bool:
        """Decide whether to skip a file."""
        if self._gitignore_spec.match_file(rel_path):
            return True
        if file_path.suffix.lower() in self.binary_extensions:
            return True
        try:
            size = file_path.stat().st_size
        except OSError:
            return True
        if size > self.max_file_size or size == 0:
            return True
        return False

    def read_files(self) -> list[FileInfo]:
        """Read all eligible text files from the repository.

        Returns a list of FileInfo sorted by path.
        """
        files: list[FileInfo] = []

        for file_path in sorted(self.repo_path.rglob("*")):
            if not file_path.is_file():
                continue

            rel_path = str(file_path.relative_to(self.repo_path))
            if self._should_skip(rel_path, file_path):
                continue

            try:
                content = file_path.read_text(encoding="utf-8", errors="replace")
            except (OSError, UnicodeDecodeError):
                continue

            files.append(FileInfo(
                path=rel_path,
                content=content,
                size=len(content.encode("utf-8")),
                extension=file_path.suffix.lower(),
                line_count=content.count("\n") + 1,
            ))

            if len(files) >= self.max_files:
                break

        return files

    def get_tree(self, files: list[FileInfo] | None = None) -> str:
        """Return an indented file tree string for the repo."""
        if files is None:
            files = self.read_files()

        lines: list[str] = []
        for f in files:
            depth = f.path.count("/")
            indent = "  " * depth
            name = f.path.rsplit("/", 1)[-1]
            lines.append(f"{indent}{name}")

        return "\n".join(lines)
