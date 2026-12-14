"""FastAPI single-port application for Muse Video Studio."""
from __future__ import annotations

import json
import re
import shutil
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import yt_dlp
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.config import (
    COOKIES_PATH,
    FRONTEND_DIST_DIR,
    JOBS_STORAGE_DIR,
    ensure_directories,
    load_dotenv_file,
)
from backend.db import (
    get_all_settings,
    get_conn,
    get_setting,
    init_db,
    row_to_dict,
    update_settings,
    utc_now,
)
from backend.services.ai_service import resolve_gemini_api_key
from backend.services.media_tools import AuthRequiredError, analyze_url, get_ffmpeg_exe
from backend.services.pipeline import (
    get_job_full,
    render_ai_film_job,
    rerender_translate_job,
    run_ai_film_storyboard,
    run_code_video_job,
    run_translate_job,
    submit_background,
)
from backend.services.skill_loader import (
    build_skill_snapshot,
    get_skill,
    list_skills,
    parse_frontmatter,
    sync_skills_from_disk,
)
from backend.services.url_utils import UnsafeUrlError, detect_platform, extract_urls, validate_public_url

load_dotenv_file()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_directories()
    init_db()
    sync_skills_from_disk()
    # Mark jobs interrupted by an unexpected server restart cleanly
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE jobs
            SET status = 'failed',
                current_step = 'Bị gián đoạn khi máy chủ khởi động lại',
                error_message = 'Server restarted while job was running. Please retry.',
                updated_at = ?
            WHERE status IN ('analyzing','downloading','transcribing','translating','generating_media','generating_audio','rendering')
            """,
            (utc_now(),),
        )
    yield


app = FastAPI(
    title="Muse AI Video Studio",
    description="Single-port local studio for Chinese->Vietnamese video translation/dubbing, AI short film creation, and skill-guided motion video generation.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------

class SourceAnalyzeRequest(BaseModel):
    raw_text: str = Field(..., min_length=1, description="Raw URL or Chinese mobile share snippet")


class SkillCreateRequest(BaseModel):
    slug: str | None = None
    name: str = Field(..., min_length=1)
    description: str = ""
    category: str = "general"
    mode: str = "all"
    content: str = Field(..., min_length=1)
    status: str = "published"


class SkillUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    category: str | None = None
    mode: str | None = None
    content: str | None = None
    status: str | None = None


class SkillImportRequest(BaseModel):
    markdown: str = Field(..., min_length=1)
    mode: str = "all"


class TranslateJobCreateRequest(BaseModel):
    raw_input: str = Field(..., min_length=1, description="URL or Chinese share text")
    title: str = ""
    skill_ids: list[int | str] = Field(default_factory=lambda: ["zh-vi-translation", "vietnamese-narration"])
    burn_subtitles: bool = True
    voice: str = ""
    edge_voice: str = ""


class SegmentUpdateRequest(BaseModel):
    translated_text: str = Field(..., min_length=1)
    start_sec: float | None = None
    end_sec: float | None = None


class AiFilmCreateRequest(BaseModel):
    idea: str = Field(..., min_length=3)
    title: str = ""
    aspect_ratio: str = "16:9"
    num_scenes: int = 4
    skill_ids: list[int | str] = Field(default_factory=lambda: ["ai-film-storyboard", "vietnamese-narration"])
    burn_subtitles: bool = True
    voice: str = ""
    edge_voice: str = ""
    auto_render: bool = False


class SceneItemPayload(BaseModel):
    id: int | None = None
    idx: int
    title: str
    visual_prompt: str
    narration_text: str
    duration_sec: float = 4.5
    camera_motion: str = "zoom_in"


class ScenesUpdateRequest(BaseModel):
    scenes: list[SceneItemPayload]


class CodeVideoCreateRequest(BaseModel):
    idea: str = Field(..., min_length=3)
    title: str = ""
    aspect_ratio: str = "16:9"
    duration_sec: int = 12
    skill_ids: list[int | str] = Field(default_factory=lambda: ["ext-hyperframes"])


class SettingsUpdateRequest(BaseModel):
    gemini_api_key: str | None = None
    gemini_text_model: str | None = None
    gemini_tts_model: str | None = None
    gemini_image_model: str | None = None
    default_voice: str | None = None
    edge_tts_voice: str | None = None
    default_burn_subtitles: str | None = None
    duck_original_db: str | None = None
    daily_budget_vnd: str | None = None


class CookiesUploadRequest(BaseModel):
    content: str = Field(..., min_length=1)


class MuseSubmitRequest(BaseModel):
    mode: str = Field("translate", description="translate | ai_film | code_video")
    url: str = ""
    idea: str = ""
    title: str = ""
    skill_slugs: list[str] = Field(default_factory=list)
    aspect_ratio: str = "16:9"
    num_scenes: int = 4
    duration_sec: int = 12
    burn_subtitles: bool = True
    auto_render: bool = True


# ---------------------------------------------------------------------------
# Health & Settings
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health() -> dict[str, Any]:
    ffmpeg_ok = False
    ffmpeg_path = ""
    try:
        ffmpeg_path = get_ffmpeg_exe()
        ffmpeg_ok = bool(ffmpeg_path)
    except Exception:
        pass
    skills_count = len(list_skills())
    return {
        "status": "ok",
        "ffmpeg_available": ffmpeg_ok,
        "ffmpeg_path": ffmpeg_path,
        "yt_dlp_version": yt_dlp.version.__version__,
        "skills_count": skills_count,
        "gemini_configured": bool(resolve_gemini_api_key()),
        "cookies_configured": COOKIES_PATH.is_file(),
    }


@app.get("/api/settings")
def api_get_settings() -> dict[str, Any]:
    data = get_all_settings(mask_secrets=True)
    data["env_gemini_configured"] = "true" if bool(resolve_gemini_api_key()) else "false"
    data["cookies_file_exists"] = "true" if COOKIES_PATH.is_file() else "false"
    return data


@app.put("/api/settings")
def api_update_settings(req: SettingsUpdateRequest) -> dict[str, Any]:
    update_settings(req.model_dump(exclude_none=True))
    return api_get_settings()


@app.post("/api/settings/cookies")
def api_save_cookies(req: CookiesUploadRequest) -> dict[str, Any]:
    COOKIES_PATH.parent.mkdir(parents=True, exist_ok=True)
    COOKIES_PATH.write_text(req.content.strip() + "\n", encoding="utf-8")
    update_settings({"cookies_path": str(COOKIES_PATH)})
    return {"ok": True, "path": str(COOKIES_PATH), "bytes": COOKIES_PATH.stat().st_size}


# ---------------------------------------------------------------------------
# Skills CRUD & Sync
# ---------------------------------------------------------------------------

@app.get("/api/skills")
def api_list_skills(mode: str | None = None, source_type: str | None = None) -> list[dict[str, Any]]:
    return list_skills(mode=mode, source_type=source_type)


@app.get("/api/skills/{skill_id}")
def api_get_skill(skill_id: str) -> dict[str, Any]:
    skill = get_skill(skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    return skill


@app.post("/api/skills/rescan")
def api_rescan_skills() -> dict[str, Any]:
    count = sync_skills_from_disk()
    return {"synced": count, "total": len(list_skills())}


@app.post("/api/skills")
def api_create_skill(req: SkillCreateRequest) -> dict[str, Any]:
    base_slug = re.sub(r"[^a-z0-9-]+", "-", (req.slug or req.name).lower()).strip("-") or f"skill-{uuid.uuid4().hex[:6]}"
    now = utc_now()
    with get_conn() as conn:
        exists = conn.execute("SELECT id FROM skills WHERE slug = ?", (base_slug,)).fetchone()
        slug = f"{base_slug}-{uuid.uuid4().hex[:4]}" if exists else base_slug
        cur = conn.execute(
            """
            INSERT INTO skills(slug, name, description, category, mode, source_type, file_path, content, version, status, updated_at)
            VALUES (?, ?, ?, ?, ?, 'custom', '', ?, 1, ?, ?)
            """,
            (slug, req.name, req.description, req.category, req.mode, req.content, req.status, now),
        )
        new_id = cur.lastrowid
    created = get_skill(int(new_id))
    assert created is not None
    return created


@app.post("/api/skills/import")
def api_import_skill(req: SkillImportRequest) -> dict[str, Any]:
    meta, _ = parse_frontmatter(req.markdown)
    name = meta.get("name") or f"Imported Skill {uuid.uuid4().hex[:4]}"
    return api_create_skill(
        SkillCreateRequest(
            slug=meta.get("name"),
            name=name,
            description=meta.get("description") or "Imported Markdown skill",
            category=meta.get("category") or "general",
            mode=meta.get("mode") or req.mode,
            content=req.markdown,
            status="published",
        )
    )


@app.put("/api/skills/{skill_id}")
def api_update_skill(skill_id: str, req: SkillUpdateRequest) -> dict[str, Any]:
    skill = get_skill(skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    updates = req.model_dump(exclude_none=True)
    if not updates:
        return skill
    new_version = int(skill["version"]) + (1 if updates.get("status") == "published" or "content" in updates else 0)
    updates["version"] = new_version
    updates["source_type"] = "custom" if skill["source_type"] == "custom" else skill["source_type"]
    updates["updated_at"] = utc_now()
    cols = ", ".join(f"{k} = ?" for k in updates)
    vals = list(updates.values()) + [skill["id"]]
    with get_conn() as conn:
        conn.execute(f"UPDATE skills SET {cols} WHERE id = ?", vals)
    updated = get_skill(skill["id"])
    assert updated is not None
    return updated


# ---------------------------------------------------------------------------
# Source URL Extraction & Analysis
# ---------------------------------------------------------------------------

@app.post("/api/sources/analyze")
def api_analyze_source(req: SourceAnalyzeRequest) -> dict[str, Any]:
    urls = extract_urls(req.raw_text)
    if not urls:
        raise HTTPException(status_code=400, detail="Không tìm thấy URL hợp lệ trong văn bản đã dán.")
    target_url = urls[0]
    try:
        validate_public_url(target_url, resolve_dns=True)
    except UnsafeUrlError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    platform = detect_platform(target_url)
    cookies = get_setting("cookies_path", "") or (str(COOKIES_PATH) if COOKIES_PATH.is_file() else "")
    try:
        meta = analyze_url(target_url, cookies_path=cookies or None)
        return {
            "url": target_url,
            "all_urls": urls,
            "platform": platform,
            "verified": True,
            "needs_auth": False,
            "metadata": meta,
        }
    except AuthRequiredError as exc:
        return {
            "url": target_url,
            "all_urls": urls,
            "platform": platform,
            "verified": False,
            "needs_auth": True,
            "error": str(exc),
            "metadata": {},
        }
    except Exception as exc:
        return {
            "url": target_url,
            "all_urls": urls,
            "platform": platform,
            "verified": False,
            "needs_auth": False,
            "error": str(exc),
            "metadata": {},
        }


# ---------------------------------------------------------------------------
# Jobs: Translate, AI Film, Code Video, Media Streaming
# ---------------------------------------------------------------------------

def _create_job_row(
    mode: str,
    title: str,
    source_url: str = "",
    platform: str = "",
    source_file_path: str = "",
    skill_ids: list[int | str] | None = None,
    config: dict[str, Any] | None = None,
) -> str:
    job_id = uuid.uuid4().hex[:12]
    snapshot = build_skill_snapshot(skill_ids)
    now = utc_now()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO jobs(
                id, mode, title, status, progress, current_step,
                source_url, normalized_url, platform, source_file_path,
                skill_snapshot_json, config_json, metadata_json,
                created_at, updated_at
            )
            VALUES (?, ?, ?, 'queued', 5, 'Đã nhận công việc', ?, ?, ?, ?, ?, ?, '{}', ?, ?)
            """,
            (
                job_id,
                mode,
                title or f"Job {job_id}",
                source_url,
                source_url,
                platform,
                source_file_path,
                json.dumps(snapshot, ensure_ascii=False),
                json.dumps(config or {}, ensure_ascii=False),
                now,
                now,
            ),
        )
    return job_id


@app.get("/api/jobs")
def api_list_jobs(mode: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
    query = "SELECT * FROM jobs WHERE 1=1"
    params: list[Any] = []
    if mode and mode != "all":
        query += " AND mode = ?"
        params.append(mode)
    if status and status != "all":
        query += " AND status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC LIMIT 100"
    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return [row_to_dict(r) for r in rows if r is not None]


@app.get("/api/jobs/{job_id}")
def api_get_job(job_id: str) -> dict[str, Any]:
    job = get_job_full(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.get("code_project_dir") and Path(job["code_project_dir"]).is_dir():
        proj = Path(job["code_project_dir"])
        files: dict[str, str] = {}
        for fname in ("index.html", "Composition.tsx"):
            fp = proj / fname
            if fp.is_file():
                files[fname] = fp.read_text(encoding="utf-8", errors="replace")
        job["code_files"] = files
    return job


@app.delete("/api/jobs/{job_id}")
def api_delete_job(job_id: str) -> dict[str, Any]:
    job = get_job_full(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    with get_conn() as conn:
        conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
    job_dir = JOBS_STORAGE_DIR / job_id
    if job_dir.is_dir():
        shutil.rmtree(job_dir, ignore_errors=True)
    if job.get("code_project_dir") and Path(job["code_project_dir"]).is_dir():
        shutil.rmtree(job["code_project_dir"], ignore_errors=True)
    return {"deleted": True, "id": job_id}


@app.post("/api/jobs/translate")
def api_create_translate_job(req: TranslateJobCreateRequest) -> dict[str, Any]:
    urls = extract_urls(req.raw_input)
    if not urls:
        raise HTTPException(status_code=400, detail="Không tìm thấy URL video hợp lệ.")
    url = urls[0]
    try:
        validate_public_url(url, resolve_dns=True)
    except UnsafeUrlError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    platform = detect_platform(url)
    job_id = _create_job_row(
        mode="translate",
        title=req.title or url,
        source_url=url,
        platform=platform,
        skill_ids=req.skill_ids,
        config={
            "burn_subtitles": req.burn_subtitles,
            "voice": req.voice,
            "edge_voice": req.edge_voice,
        },
    )
    submit_background(run_translate_job, job_id)
    job = get_job_full(job_id)
    assert job is not None
    return job


@app.post("/api/jobs/translate/upload")
async def api_upload_translate_job(
    file: UploadFile = File(...),
    title: str = Form(""),
    skill_ids_json: str = Form('["zh-vi-translation","vietnamese-narration"]'),
    burn_subtitles: bool = Form(True),
    voice: str = Form(""),
    edge_voice: str = Form(""),
) -> dict[str, Any]:
    try:
        skill_ids = json.loads(skill_ids_json)
    except json.JSONDecodeError:
        skill_ids = ["zh-vi-translation", "vietnamese-narration"]

    job_id = _create_job_row(
        mode="translate",
        title=title or (file.filename or "Uploaded Video"),
        platform="upload",
        skill_ids=skill_ids,
        config={"burn_subtitles": burn_subtitles, "voice": voice, "edge_voice": edge_voice},
    )
    job_dir = JOBS_STORAGE_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "source.mp4").suffix or ".mp4"
    dest = job_dir / f"source{suffix}"
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    with get_conn() as conn:
        conn.execute("UPDATE jobs SET source_file_path = ? WHERE id = ?", (str(dest), job_id))

    submit_background(run_translate_job, job_id)
    job = get_job_full(job_id)
    assert job is not None
    return job


@app.put("/api/jobs/{job_id}/segments/{seg_id}")
def api_update_segment(job_id: str, seg_id: int, req: SegmentUpdateRequest) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM segments WHERE id = ? AND job_id = ?", (seg_id, job_id)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Segment not found")
        start_sec = req.start_sec if req.start_sec is not None else row["start_sec"]
        end_sec = req.end_sec if req.end_sec is not None else row["end_sec"]
        conn.execute(
            """
            UPDATE segments
            SET translated_text = ?, start_sec = ?, end_sec = ?, needs_regen = 1
            WHERE id = ? AND job_id = ?
            """,
            (req.translated_text, start_sec, end_sec, seg_id, job_id),
        )
        updated = conn.execute("SELECT * FROM segments WHERE id = ?", (seg_id,)).fetchone()
    assert updated is not None
    return dict(updated)


@app.post("/api/jobs/{job_id}/rerender")
def api_rerender_job(job_id: str) -> dict[str, Any]:
    job = get_job_full(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["mode"] != "translate":
        raise HTTPException(status_code=400, detail="Only translate jobs support segment rerender")
    submit_background(rerender_translate_job, job_id)
    return {"ok": True, "job_id": job_id, "status": "generating_audio"}


@app.post("/api/jobs/ai-film")
def api_create_ai_film(req: AiFilmCreateRequest) -> dict[str, Any]:
    job_id = _create_job_row(
        mode="ai_film",
        title=req.title or req.idea.splitlines()[0][:80],
        skill_ids=req.skill_ids,
        config={
            "idea": req.idea,
            "aspect_ratio": req.aspect_ratio,
            "num_scenes": req.num_scenes,
            "burn_subtitles": req.burn_subtitles,
            "voice": req.voice,
            "edge_voice": req.edge_voice,
        },
    )
    submit_background(run_ai_film_storyboard, job_id, req.auto_render)
    job = get_job_full(job_id)
    assert job is not None
    return job


@app.put("/api/jobs/{job_id}/scenes")
def api_update_scenes(job_id: str, req: ScenesUpdateRequest) -> dict[str, Any]:
    job = get_job_full(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    with get_conn() as conn:
        conn.execute("DELETE FROM scenes WHERE job_id = ?", (job_id,))
        for idx, sc in enumerate(req.scenes):
            conn.execute(
                """
                INSERT INTO scenes(job_id, idx, title, visual_prompt, narration_text, duration_sec, camera_motion, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'ready')
                """,
                (job_id, idx, sc.title, sc.visual_prompt, sc.narration_text, sc.duration_sec, sc.camera_motion),
            )
    updated = get_job_full(job_id)
    assert updated is not None
    return updated


@app.post("/api/jobs/{job_id}/render-film")
def api_render_film(job_id: str) -> dict[str, Any]:
    job = get_job_full(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["mode"] != "ai_film":
        raise HTTPException(status_code=400, detail="Job is not an AI film job")
    submit_background(render_ai_film_job, job_id)
    return {"ok": True, "job_id": job_id, "status": "generating_media"}


@app.post("/api/jobs/code-video")
def api_create_code_video(req: CodeVideoCreateRequest) -> dict[str, Any]:
    job_id = _create_job_row(
        mode="code_video",
        title=req.title or req.idea.splitlines()[0][:80],
        skill_ids=req.skill_ids,
        config={
            "idea": req.idea,
            "aspect_ratio": req.aspect_ratio,
            "duration_sec": req.duration_sec,
        },
    )
    submit_background(run_code_video_job, job_id)
    job = get_job_full(job_id)
    assert job is not None
    return job


@app.get("/api/jobs/{job_id}/code-preview", response_class=HTMLResponse)
def api_code_preview(job_id: str) -> HTMLResponse:
    job = get_job_full(job_id)
    if not job or not job.get("code_project_dir"):
        raise HTTPException(status_code=404, detail="Code preview not ready")
    index_html = Path(job["code_project_dir"]) / "index.html"
    if not index_html.is_file():
        raise HTTPException(status_code=404, detail="index.html not found")
    return HTMLResponse(content=index_html.read_text(encoding="utf-8"))


@app.get("/api/media/{job_id}/{artifact}")
def api_get_media(job_id: str, artifact: str) -> FileResponse:
    job = get_job_full(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job_dir = JOBS_STORAGE_DIR / job_id

    if artifact == "output.mp4" and job.get("output_video_path"):
        p = Path(job["output_video_path"])
        if p.is_file():
            return FileResponse(p, media_type="video/mp4", filename=f"{job_id}.mp4")
    elif artifact == "subtitles.srt" and job.get("output_srt_path"):
        p = Path(job["output_srt_path"])
        if p.is_file():
            return FileResponse(p, media_type="text/plain; charset=utf-8", filename=f"{job_id}.srt")
    elif artifact == "source.mp4" and job.get("source_file_path"):
        p = Path(job["source_file_path"])
        if p.is_file():
            return FileResponse(p, media_type="video/mp4", filename=p.name)
    elif re.fullmatch(r"scene_\d+\.png", artifact):
        p = job_dir / artifact
        if p.is_file():
            return FileResponse(p, media_type="image/png", filename=artifact)

    raise HTTPException(status_code=404, detail="Media artifact not found")


# ---------------------------------------------------------------------------
# Muse.ai Convenience Endpoint
# ---------------------------------------------------------------------------

@app.post("/api/muse/submit")
def api_muse_submit(req: MuseSubmitRequest) -> dict[str, Any]:
    """Single endpoint designed for muse.ai Custom Connector / agent automation."""
    if req.mode == "translate":
        if not req.url.strip():
            raise HTTPException(status_code=400, detail="url is required for translate mode")
        skills = req.skill_slugs or ["zh-vi-translation", "vietnamese-narration"]
        job = api_create_translate_job(
            TranslateJobCreateRequest(
                raw_input=req.url,
                title=req.title,
                skill_ids=skills,
                burn_subtitles=req.burn_subtitles,
            )
        )
    elif req.mode == "ai_film":
        if not req.idea.strip():
            raise HTTPException(status_code=400, detail="idea is required for ai_film mode")
        skills = req.skill_slugs or ["ai-film-storyboard", "vietnamese-narration"]
        job = api_create_ai_film(
            AiFilmCreateRequest(
                idea=req.idea,
                title=req.title,
                aspect_ratio=req.aspect_ratio,
                num_scenes=req.num_scenes,
                skill_ids=skills,
                burn_subtitles=req.burn_subtitles,
                auto_render=req.auto_render,
            )
        )
    elif req.mode == "code_video":
        if not req.idea.strip():
            raise HTTPException(status_code=400, detail="idea is required for code_video mode")
        skills = req.skill_slugs or ["ext-hyperframes"]
        job = api_create_code_video(
            CodeVideoCreateRequest(
                idea=req.idea,
                title=req.title,
                aspect_ratio=req.aspect_ratio,
                duration_sec=req.duration_sec,
                skill_ids=skills,
            )
        )
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported mode: {req.mode}")

    job_id = job["id"]
    return {
        "job_id": job_id,
        "mode": job["mode"],
        "status": job["status"],
        "status_url": f"/api/jobs/{job_id}",
        "video_url": f"/api/media/{job_id}/output.mp4",
        "srt_url": f"/api/media/{job_id}/subtitles.srt",
        "code_preview_url": f"/api/jobs/{job_id}/code-preview",
    }


# ---------------------------------------------------------------------------
# Static Frontend SPA Serving
# ---------------------------------------------------------------------------

if (FRONTEND_DIST_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST_DIR / "assets")), name="assets")


@app.get("/{full_path:path}", response_class=HTMLResponse)
def serve_spa(full_path: str) -> HTMLResponse:
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API endpoint not found")
    index_file = FRONTEND_DIST_DIR / "index.html"
    if index_file.is_file():
        return HTMLResponse(content=index_file.read_text(encoding="utf-8"))
    return HTMLResponse(
        content=(
            "<html><body style='font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:40px'>"
            "<h1>Muse AI Video Studio Backend Running</h1>"
            "<p>Frontend chưa được build (<code>frontend/dist/index.html</code>). "
            "API docs: <a href='/docs' style='color:#38bdf8'>/docs</a></p>"
            "</body></html>"
        )
    )
