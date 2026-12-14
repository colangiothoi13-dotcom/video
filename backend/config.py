"""Application paths, environment loading, and default configuration."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent
SKILLS_DIR: Path = BASE_DIR / "skills"
EXTERNAL_SKILLS_DIR: Path = SKILLS_DIR / "external"
DEFAULT_SKILLS_DIR: Path = SKILLS_DIR / "default"
DATA_DIR: Path = BASE_DIR / "data"
STORAGE_DIR: Path = BASE_DIR / "storage"
JOBS_STORAGE_DIR: Path = STORAGE_DIR / "jobs"
CODE_PROJECTS_DIR: Path = STORAGE_DIR / "code_projects"
FRONTEND_DIST_DIR: Path = BASE_DIR / "frontend" / "dist"
DB_PATH: Path = DATA_DIR / "app.db"
COOKIES_PATH: Path = DATA_DIR / "cookies.txt"


def load_dotenv_file(env_path: Path | None = None) -> None:
    """Load simple KEY=VALUE pairs from .env without overriding existing env vars."""
    target = env_path or (BASE_DIR / ".env")
    if not target.is_file():
        return
    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def ensure_directories() -> None:
    """Ensure runtime data and storage directories exist."""
    for directory in (DATA_DIR, STORAGE_DIR, JOBS_STORAGE_DIR, CODE_PROJECTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)


DEFAULT_SETTINGS: dict[str, str] = {
    "gemini_api_key": "",
    "gemini_text_model": "gemini-2.5-flash",
    "gemini_tts_model": "gemini-2.5-flash-preview-tts",
    "gemini_image_model": "imagen-3.0-generate-002",
    "default_voice": "Kore",
    "edge_tts_voice": "vi-VN-HoaiMyNeural",
    "default_burn_subtitles": "true",
    "duck_original_db": "-14",
    "cookies_path": "",
    "daily_budget_vnd": "150000",
}

SECRET_SETTING_KEYS: set[str] = {"gemini_api_key"}
