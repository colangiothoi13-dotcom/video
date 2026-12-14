"""Skill loader, parser, CRUD, and job snapshot management."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from backend.config import DEFAULT_SKILLS_DIR, EXTERNAL_SKILLS_DIR
from backend.db import get_conn, utc_now

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?", re.DOTALL)


def parse_frontmatter(markdown_text: str) -> tuple[dict[str, str], str]:
    """Extract simple YAML key: value frontmatter from a SKILL.md string."""
    match = _FRONTMATTER_RE.match(markdown_text)
    if not match:
        return {}, markdown_text
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    body = markdown_text[match.end() :]
    return meta, body


def _infer_external_metadata(path: Path, repo_name: str, meta: dict[str, str]) -> tuple[str, str, str, str]:
    slug_raw = f"ext-{repo_name}-{path.parent.name}".lower()
    if path.parent.name.lower() == repo_name.lower():
        slug_raw = f"ext-{repo_name}".lower()
    slug = re.sub(r"[^a-z0-9-]+", "-", slug_raw).strip("-")
    name = meta.get("name") or f"{repo_name} / {path.parent.name}"
    desc = meta.get("description") or f"External skill from {repo_name} ({path.name})"
    category = meta.get("category") or "code_video"
    mode = meta.get("mode") or "code_video"
    return slug, name, desc, category if mode != "all" else "code_video"


def discover_skill_files() -> list[dict[str, str]]:
    """Discover SKILL.md (and root README.md fallback for external repos) on disk."""
    discovered: list[dict[str, str]] = []
    seen_slugs: set[str] = set()

    if DEFAULT_SKILLS_DIR.is_dir():
        for skill_md in sorted(DEFAULT_SKILLS_DIR.rglob("SKILL.md")):
            text = skill_md.read_text(encoding="utf-8", errors="replace")
            meta, _ = parse_frontmatter(text)
            slug = re.sub(r"[^a-z0-9-]+", "-", (meta.get("name") or skill_md.parent.name).lower()).strip("-")
            if slug in seen_slugs:
                continue
            seen_slugs.add(slug)
            discovered.append(
                {
                    "slug": slug,
                    "name": meta.get("name") or skill_md.parent.name,
                    "description": meta.get("description") or "",
                    "category": meta.get("category") or "general",
                    "mode": meta.get("mode") or "all",
                    "source_type": "default",
                    "file_path": str(skill_md),
                    "content": text,
                }
            )

    if EXTERNAL_SKILLS_DIR.is_dir():
        for repo_dir in sorted(p for p in EXTERNAL_SKILLS_DIR.iterdir() if p.is_dir()):
            repo_name = repo_dir.name
            skill_files = sorted(repo_dir.rglob("SKILL.md"))
            # Ignore node_modules or .git if any remain
            skill_files = [
                f for f in skill_files if "node_modules" not in f.parts and ".git" not in f.parts
            ]
            if not skill_files:
                readme = repo_dir / "README.md"
                if readme.is_file():
                    skill_files = [readme]

            for f in skill_files:
                text = f.read_text(encoding="utf-8", errors="replace")
                meta, _ = parse_frontmatter(text)
                slug, name, desc, category = _infer_external_metadata(f, repo_name, meta)
                # Ensure unique slug if multiple nested SKILL.md share parent name
                base_slug = slug
                suffix = 2
                while slug in seen_slugs:
                    slug = f"{base_slug}-{suffix}"
                    suffix += 1
                seen_slugs.add(slug)
                discovered.append(
                    {
                        "slug": slug,
                        "name": name,
                        "description": desc,
                        "category": category,
                        "mode": meta.get("mode") or "code_video",
                        "source_type": "external",
                        "file_path": str(f),
                        "content": text,
                    }
                )
    return discovered


def sync_skills_from_disk() -> int:
    """Sync disk skills into SQLite without overwriting custom-edited skills."""
    items = discover_skill_files()
    now = utc_now()
    with get_conn() as conn:
        for item in items:
            existing = conn.execute(
                "SELECT id, source_type, content FROM skills WHERE slug = ?",
                (item["slug"],),
            ).fetchone()
            if existing is None:
                conn.execute(
                    """
                    INSERT INTO skills(slug, name, description, category, mode, source_type, file_path, content, version, status, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 'published', ?)
                    """,
                    (
                        item["slug"],
                        item["name"],
                        item["description"],
                        item["category"],
                        item["mode"],
                        item["source_type"],
                        item["file_path"],
                        item["content"],
                        now,
                    ),
                )
            elif existing["source_type"] != "custom" and existing["content"] == "":
                conn.execute(
                    "UPDATE skills SET content = ?, file_path = ?, updated_at = ? WHERE id = ?",
                    (item["content"], item["file_path"], now, existing["id"]),
                )
    return len(items)


def list_skills(mode: str | None = None, source_type: str | None = None) -> list[dict[str, Any]]:
    query = "SELECT * FROM skills WHERE 1=1"
    params: list[Any] = []
    if mode and mode != "all":
        query += " AND (mode = ? OR mode = 'all')"
        params.append(mode)
    if source_type and source_type != "all":
        query += " AND source_type = ?"
        params.append(source_type)
    query += " ORDER BY CASE source_type WHEN 'default' THEN 0 WHEN 'external' THEN 1 ELSE 2 END, name ASC"
    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def get_skill(skill_id_or_slug: int | str) -> dict[str, Any] | None:
    with get_conn() as conn:
        if isinstance(skill_id_or_slug, int) or str(skill_id_or_slug).isdigit():
            row = conn.execute("SELECT * FROM skills WHERE id = ?", (int(skill_id_or_slug),)).fetchone()
        else:
            row = conn.execute("SELECT * FROM skills WHERE slug = ?", (str(skill_id_or_slug),)).fetchone()
    return dict(row) if row else None


def build_skill_snapshot(skill_identifiers: list[int | str] | None) -> list[dict[str, Any]]:
    """Capture immutable snapshot of published skills for a job (BR-07)."""
    if not skill_identifiers:
        return []
    snapshot: list[dict[str, Any]] = []
    seen: set[int] = set()
    for ident in skill_identifiers:
        s = get_skill(ident)
        if s and s["id"] not in seen:
            seen.add(s["id"])
            snapshot.append(
                {
                    "id": s["id"],
                    "slug": s["slug"],
                    "name": s["name"],
                    "category": s["category"],
                    "mode": s["mode"],
                    "version": s["version"],
                    "content": s["content"],
                }
            )
    return snapshot


def snapshot_to_instruction_text(snapshot_json: str, max_chars: int = 12000) -> str:
    """Combine snapshotted skills into prompt instructions within safe char budget."""
    try:
        items = json.loads(snapshot_json) if isinstance(snapshot_json, str) else snapshot_json
    except json.JSONDecodeError:
        return ""
    if not items:
        return ""
    parts: list[str] = []
    used = 0
    for item in items:
        chunk = f"### Skill: {item.get('name', item.get('slug'))} (v{item.get('version', 1)})\n{item.get('content', '')}\n"
        if used + len(chunk) > max_chars:
            remaining = max(500, max_chars - used)
            parts.append(chunk[:remaining] + "\n...(truncated)")
            break
        parts.append(chunk)
        used += len(chunk)
    return "\n".join(parts)
