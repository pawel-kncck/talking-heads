"""Configuration loading and defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class TTSConfig:
    provider: str = "openai"
    openai_voice_a: str = "onyx"
    openai_voice_b: str = "nova"


@dataclass
class GoogleDriveConfig:
    folder_id: str = ""


@dataclass
class EpisodeConfig:
    target_duration: int = 7  # minutes
    language: str = "en"


@dataclass
class AnalyzerConfig:
    max_file_size: int = 100_000  # bytes — skip files larger than this
    max_files: int = 500  # max files to consider
    context_budget: int = 80_000  # chars to send to script generator
    binary_extensions: frozenset[str] = field(default_factory=lambda: frozenset({
        ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".svg",
        ".woff", ".woff2", ".ttf", ".eot",
        ".zip", ".tar", ".gz", ".bz2", ".7z", ".rar",
        ".pdf", ".doc", ".docx", ".xls", ".xlsx",
        ".pyc", ".pyo", ".so", ".dll", ".dylib", ".o", ".a",
        ".exe", ".bin", ".dat", ".db", ".sqlite",
        ".mp3", ".mp4", ".wav", ".avi", ".mov",
        ".lock",
    }))


@dataclass
class Config:
    tts: TTSConfig = field(default_factory=TTSConfig)
    google_drive: GoogleDriveConfig = field(default_factory=GoogleDriveConfig)
    episode: EpisodeConfig = field(default_factory=EpisodeConfig)
    analyzer: AnalyzerConfig = field(default_factory=AnalyzerConfig)
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    @classmethod
    def load(cls, path: Path | None = None) -> Config:
        """Load config from YAML file, falling back to defaults + env vars."""
        config = cls()

        config_path = path or Path.home() / ".talking-heads" / "config.yaml"
        if config_path.exists():
            with open(config_path) as f:
                data = yaml.safe_load(f) or {}

            if "tts" in data:
                for k, v in data["tts"].items():
                    if hasattr(config.tts, k):
                        setattr(config.tts, k, v)
            if "google_drive" in data:
                for k, v in data["google_drive"].items():
                    if hasattr(config.google_drive, k):
                        setattr(config.google_drive, k, v)
            if "episode" in data:
                for k, v in data["episode"].items():
                    if hasattr(config.episode, k):
                        setattr(config.episode, k, v)

        config.anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        config.openai_api_key = os.environ.get("OPENAI_API_KEY", "")

        return config
