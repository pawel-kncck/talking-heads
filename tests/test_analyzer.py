"""Tests for the analyzer module."""

from __future__ import annotations

from pathlib import Path

import pytest

from talking_heads.analyzer.analyze import analyze_repo
from talking_heads.analyzer.extractor import ContextExtractor
from talking_heads.analyzer.relevance import RelevanceFilter, ScoredFile
from talking_heads.analyzer.repo_reader import FileInfo, RepoReader


@pytest.fixture
def sample_repo(tmp_path: Path) -> Path:
    """Create a small sample repository for testing."""
    # Python files
    (tmp_path / "auth.py").write_text(
        "def login(username, password):\n"
        "    \"\"\"Authenticate a user.\"\"\"\n"
        "    return check_credentials(username, password)\n"
    )
    (tmp_path / "cache.py").write_text(
        "class Cache:\n"
        "    def get(self, key):\n"
        "        return self._store.get(key)\n"
    )
    (tmp_path / "utils.py").write_text(
        "def format_date(dt):\n"
        "    return dt.strftime('%Y-%m-%d')\n"
    )

    # Subdirectory
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "user.py").write_text(
        "class User:\n"
        "    def __init__(self, username, email):\n"
        "        self.username = username\n"
        "        self.email = email\n"
    )

    # Binary file that should be skipped
    (tmp_path / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)

    # .gitignore
    (tmp_path / ".gitignore").write_text("__pycache__/\n*.pyc\n")

    # .git directory (should be skipped)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text("[core]\n")

    return tmp_path


class TestRepoReader:
    def test_reads_text_files(self, sample_repo: Path) -> None:
        reader = RepoReader(sample_repo)
        files = reader.read_files()
        paths = {f.path for f in files}

        assert "auth.py" in paths
        assert "cache.py" in paths
        assert "utils.py" in paths
        assert "models/user.py" in paths

    def test_skips_git_directory(self, sample_repo: Path) -> None:
        reader = RepoReader(sample_repo)
        files = reader.read_files()
        paths = {f.path for f in files}

        assert not any(p.startswith(".git/") for p in paths)

    def test_skips_binary_files(self, sample_repo: Path) -> None:
        from talking_heads.config import AnalyzerConfig

        config = AnalyzerConfig()
        reader = RepoReader(
            sample_repo, binary_extensions=config.binary_extensions
        )
        files = reader.read_files()
        paths = {f.path for f in files}

        assert "logo.png" not in paths

    def test_skips_large_files(self, sample_repo: Path) -> None:
        large_file = sample_repo / "huge.py"
        large_file.write_text("x = 1\n" * 50_000)

        reader = RepoReader(sample_repo, max_file_size=1000)
        files = reader.read_files()
        paths = {f.path for f in files}

        assert "huge.py" not in paths

    def test_respects_max_files(self, sample_repo: Path) -> None:
        reader = RepoReader(sample_repo, max_files=2)
        files = reader.read_files()

        assert len(files) == 2

    def test_file_info_has_correct_metadata(self, sample_repo: Path) -> None:
        reader = RepoReader(sample_repo)
        files = reader.read_files()
        auth = next(f for f in files if f.path == "auth.py")

        assert auth.extension == ".py"
        assert auth.line_count > 0
        assert auth.size > 0
        assert "login" in auth.content

    def test_invalid_repo_path_raises(self) -> None:
        with pytest.raises(ValueError, match="does not exist"):
            RepoReader("/nonexistent/path")

    def test_get_tree(self, sample_repo: Path) -> None:
        reader = RepoReader(sample_repo)
        tree = reader.get_tree()
        assert "auth.py" in tree
        assert "user.py" in tree


class TestRelevanceFilter:
    def _make_file(self, path: str, content: str) -> FileInfo:
        return FileInfo(
            path=path,
            content=content,
            size=len(content),
            extension=Path(path).suffix,
            line_count=content.count("\n") + 1,
        )

    def test_ranks_matching_files_higher(self) -> None:
        files = [
            self._make_file("auth.py", "def login(user, password): pass"),
            self._make_file("cache.py", "class Cache: pass"),
        ]
        rf = RelevanceFilter("authentication login")
        ranked = rf.rank(files)

        assert ranked[0].file.path == "auth.py"
        assert ranked[0].score > ranked[1].score

    def test_filename_matches_score_higher(self) -> None:
        files = [
            self._make_file("auth.py", "some unrelated content"),
            self._make_file("utils.py", "auth auth auth auth auth"),
        ]
        rf = RelevanceFilter("auth")
        ranked = rf.rank(files)

        # auth.py should win because filename match has higher weight
        assert ranked[0].file.path == "auth.py"

    def test_top_n_limits_results(self) -> None:
        files = [
            self._make_file(f"file{i}.py", "content") for i in range(10)
        ]
        rf = RelevanceFilter("content")
        ranked = rf.rank(files, top_n=3)

        assert len(ranked) == 3

    def test_empty_prompt_returns_zero_scores(self) -> None:
        files = [self._make_file("test.py", "something")]
        rf = RelevanceFilter("")
        ranked = rf.rank(files)

        assert ranked[0].score == 0.0

    def test_extracts_camel_case_terms(self) -> None:
        rf = RelevanceFilter("getUserName")
        assert "get" in rf.terms
        assert "user" in rf.terms
        assert "name" in rf.terms

    def test_extracts_snake_case_terms(self) -> None:
        rf = RelevanceFilter("get_user_name")
        assert "get" in rf.terms
        assert "user" in rf.terms
        assert "name" in rf.terms


class TestContextExtractor:
    def _make_scored(self, path: str, content: str, score: float) -> ScoredFile:
        return ScoredFile(
            file=FileInfo(
                path=path,
                content=content,
                size=len(content),
                extension=Path(path).suffix,
                line_count=content.count("\n") + 1,
            ),
            score=score,
        )

    def test_extracts_within_budget(self) -> None:
        files = [
            self._make_scored("a.py", "x" * 100, 10.0),
            self._make_scored("b.py", "y" * 100, 5.0),
        ]
        ext = ContextExtractor(budget=150)
        chunks = ext.extract(files)

        assert len(chunks) == 2
        assert chunks[0].path == "a.py"
        assert len(chunks[0].content) == 100
        # Second file truncated
        assert len(chunks[1].content) <= 50

    def test_skips_zero_score_files(self) -> None:
        files = [
            self._make_scored("a.py", "content", 5.0),
            self._make_scored("b.py", "content", 0.0),
        ]
        ext = ContextExtractor(budget=10_000)
        chunks = ext.extract(files)

        assert len(chunks) == 1
        assert chunks[0].path == "a.py"

    def test_format_context(self) -> None:
        from talking_heads.analyzer.extractor import ContextChunk

        chunks = [
            ContextChunk(path="a.py", content="print('hello')", score=5.0),
            ContextChunk(path="b.py", content="x = 1", score=3.0),
        ]
        ext = ContextExtractor()
        formatted = ext.format_context(chunks)

        assert "=== a.py ===" in formatted
        assert "=== b.py ===" in formatted
        assert "print('hello')" in formatted


class TestAnalyzeRepo:
    def test_end_to_end(self, sample_repo: Path) -> None:
        result = analyze_repo(sample_repo, "authentication login user")

        assert result.file_count >= 4
        assert result.included_count > 0
        assert result.total_chars > 0
        assert "auth.py" in result.context
        assert result.file_tree != ""
