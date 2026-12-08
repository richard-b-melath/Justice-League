from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
STORAGE_DIR = BASE_DIR / "storage"
TRANSCRIPTS_DIR = STORAGE_DIR / "transcripts"
CASES_DIR = STORAGE_DIR / "cases"
UPLOADED_CASES_DIR = STORAGE_DIR / "uploaded_cases"
PARSED_CASES_DIR = STORAGE_DIR / "parsed_cases"


@dataclass(frozen=True)
class AppConfig:
    openai_api_key: str
    openai_model: str = "gpt-4.1"
    max_court_rounds: int = 3
    app_env: str = "development"
    request_timeout_seconds: float = 60.0
    openai_max_retries: int = 2

    @classmethod
    def from_env(cls) -> "AppConfig":
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Set it before running the simulation.\n"
                "PowerShell: $env:OPENAI_API_KEY='your_api_key_here'\n"
                "macOS/Linux: export OPENAI_API_KEY='your_api_key_here'"
            )

        return cls(
            openai_api_key=api_key,
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1").strip() or "gpt-4.1",
            max_court_rounds=_env_int("MAX_COURT_ROUNDS", 3),
            app_env=os.getenv("APP_ENV", "development").strip() or "development",
            request_timeout_seconds=_env_float("OPENAI_TIMEOUT_SECONDS", 60.0),
            openai_max_retries=_env_int("OPENAI_MAX_RETRIES", 2),
        )


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer.") from exc


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a number.") from exc
