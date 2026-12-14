"""SQLite database initialization and helpers."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from backend.config import DB_PATH, DEFAULT_SETTINGS, SECRET_SETTING_KEYS, ensure_directories

_CURRENT_DB_PATH: Path = DB_PATH


def set_db_path(path: Path) -> None:
    """Override database path (primarily for isolated tests)."""
    global _CURRENT_DB_PATH
    _CURRENT_DB_PATH = path


def get_db_path() -> Path:
    return _CURRENT_DB_PATH


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    path = get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    ensure_directories()
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT 'general',
                mode TEXT NOT NULL DEFAULT 'all',
                source_type TEXT NOT NULL DEFAULT 'custom',
                file_path TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL,
                version INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL DEFAULT 'published',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                mode TEXT NOT NULL,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued',
                progress INTEGER NOT NULL DEFAULT 0,
                current_step TEXT NOT NULL DEFAULT '',
                source_url TEXT NOT NULL DEFAULT '',
                normalized_url TEXT NOT NULL DEFAULT '',
                platform TEXT NOT NULL DEFAULT '',
                source_file_path TEXT NOT NULL DEFAULT '',
                output_video_path TEXT NOT NULL DEFAULT '',
                output_srt_path TEXT NOT NULL DEFAULT '',
                output_audio_path TEXT NOT NULL DEFAULT '',
                code_project_dir TEXT NOT NULL DEFAULT '',
                skill_snapshot_json TEXT NOT NULL DEFAULT '[]',
                config_json TEXT NOT NULL DEFAULT '{}',
                metadata_json TEXT NOT NULL DEFAULT '{}',
                error_message TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS segments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL,
                idx INTEGER NOT NULL,
                start_sec REAL NOT NULL,
                end_sec REAL NOT NULL,
                speaker TEXT NOT NULL DEFAULT '',
                original_text TEXT NOT NULL DEFAULT '',
                translated_text TEXT NOT NULL DEFAULT '',
                audio_path TEXT NOT NULL DEFAULT '',
                audio_duration_sec REAL NOT NULL DEFAULT 0.0,
                needs_regen INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'pending',
                FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS scenes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL,
                idx INTEGER NOT NULL,
                title TEXT NOT NULL DEFAULT '',
                visual_prompt TEXT NOT NULL DEFAULT '',
                narration_text TEXT NOT NULL DEFAULT '',
                duration_sec REAL NOT NULL DEFAULT 5.0,
                camera_motion TEXT NOT NULL DEFAULT 'zoom_in',
                image_path TEXT NOT NULL DEFAULT '',
                audio_path TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE
            );
            """
        )

        now = utc_now()
        for key, default_val in DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings(key, value, updated_at) VALUES (?, ?, ?)",
                (key, default_val, now),
            )


def get_all_settings(mask_secrets: bool = True) -> dict[str, str]:
    with get_conn() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    result = {**DEFAULT_SETTINGS}
    for row in rows:
        result[row["key"]] = row["value"]

    if mask_secrets:
        for secret_key in SECRET_SETTING_KEYS:
            raw = result.get(secret_key, "")
            if raw:
                tail = raw[-4:] if len(raw) >= 4 else "****"
                result[secret_key] = f"***{tail}"
                result[f"{secret_key}_configured"] = "true"
            else:
                result[secret_key] = ""
                result[f"{secret_key}_configured"] = "false"
    return result


def get_setting(key: str, default: str = "") -> str:
    with get_conn() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    if row is not None and row["value"] != "":
        return row["value"]
    return DEFAULT_SETTINGS.get(key, default)


def update_settings(updates: dict[str, Any]) -> None:
    now = utc_now()
    with get_conn() as conn:
        for key, value in updates.items():
            if value is None:
                continue
            str_val = str(value)
            # Do not overwrite an existing secret with its masked representation
            if key in SECRET_SETTING_KEYS and str_val.startswith("***"):
                continue
            conn.execute(
                """
                INSERT INTO settings(key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (key, str_val, now),
            )


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    d = dict(row)
    for json_col in ("skill_snapshot_json", "config_json", "metadata_json"):
        if json_col in d and isinstance(d[json_col], str):
            try:
                d[json_col.removesuffix("_json")] = json.loads(d[json_col])
            except json.JSONDecodeError:
                d[json_col.removesuffix("_json")] = {} if json_col != "skill_snapshot_json" else []
    return d
