"""Background job orchestration for Translate, AI Short Film, and Code Video modes."""
from __future__ import annotations

import json
import shutil
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from backend.config import CODE_PROJECTS_DIR, COOKIES_PATH, JOBS_STORAGE_DIR
from backend.db import get_conn, get_setting, row_to_dict, utc_now
from backend.services.ai_service import (
    generate_code_video_bundle,
    generate_scene_image,
    generate_storyboard,
    resolve_gemini_api_key,
    synthesize_speech_vi,
    transcribe_audio_zh,
    translate_segments_zh_vi,
)
from backend.services.media_tools import (
    AuthRequiredError,
    download_video,
    extract_audio,
    generate_srt,
    mix_and_render_translated_video,
    parse_srt_or_vtt,
    probe_media,
    render_storyboard_film,
)
from backend.services.skill_loader import snapshot_to_instruction_text

_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="video-worker")


def submit_background(fn: Any, *args: Any) -> None:
    _EXECUTOR.submit(fn, *args)


def update_job(job_id: str, **fields: Any) -> None:
    if not fields:
        return
    fields["updated_at"] = utc_now()
    cols = ", ".join(f"{k} = ?" for k in fields)
    vals = list(fields.values()) + [job_id]
    with get_conn() as conn:
        conn.execute(f"UPDATE jobs SET {cols} WHERE id = ?", vals)


def get_job_full(job_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if row is None:
            return None
        job = row_to_dict(row)
        assert job is not None
        segs = conn.execute("SELECT * FROM segments WHERE job_id = ? ORDER BY idx ASC", (job_id,)).fetchall()
        scenes = conn.execute("SELECT * FROM scenes WHERE job_id = ? ORDER BY idx ASC", (job_id,)).fetchall()
        job["segments"] = [dict(s) for s in segs]
        job["scenes"] = [dict(sc) for sc in scenes]
        return job


def _resolve_cookies_path() -> str | None:
    configured = get_setting("cookies_path", "")
    if configured and Path(configured).is_file():
        return configured
    if COOKIES_PATH.is_file():
        return str(COOKIES_PATH)
    return None


def _synthesize_segments(
    job_dir: Path,
    segments: list[dict[str, Any]],
    api_key: str,
    tts_model: str,
    gemini_voice: str,
    edge_voice: str,
) -> None:
    audio_dir = job_dir / "tts_segments"
    audio_dir.mkdir(parents=True, exist_ok=True)
    for seg in segments:
        if not seg.get("needs_regen") and seg.get("audio_path") and Path(seg["audio_path"]).is_file():
            continue
        stem = audio_dir / f"seg_{seg['idx']:04d}"
        audio_path = synthesize_speech_vi(
            text=seg["translated_text"],
            out_stem=stem,
            api_key=api_key,
            tts_model=tts_model,
            gemini_voice=gemini_voice,
            edge_voice=edge_voice,
        )
        info = probe_media(audio_path)
        with get_conn() as conn:
            conn.execute(
                """
                UPDATE segments
                SET audio_path = ?, audio_duration_sec = ?, needs_regen = 0, status = 'done'
                WHERE id = ?
                """,
                (str(audio_path), info.duration_sec, seg["id"]),
            )


def run_translate_job(job_id: str) -> None:
    """Execute Mode 1: download/read source -> extract audio -> transcribe -> translate -> TTS -> FFmpeg render."""
    job = get_job_full(job_id)
    if not job:
        return
    job_dir = JOBS_STORAGE_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    try:
        config = job.get("config", {})
        skill_text = snapshot_to_instruction_text(job.get("skill_snapshot_json", "[]"))
        api_key = resolve_gemini_api_key()
        text_model = get_setting("gemini_text_model", "gemini-2.5-flash")
        tts_model = get_setting("gemini_tts_model", "gemini-2.5-flash-preview-tts")
        gemini_voice = config.get("voice") or get_setting("default_voice", "Kore")
        edge_voice = config.get("edge_voice") or get_setting("edge_tts_voice", "vi-VN-HoaiMyNeural")
        burn_subtitles = bool(config.get("burn_subtitles", get_setting("default_burn_subtitles", "true") == "true"))
        duck_db = float(config.get("duck_original_db") or get_setting("duck_original_db", "-14"))

        source_path = Path(job["source_file_path"]) if job.get("source_file_path") else None
        sub_path: Path | None = None

        if (source_path is None or not source_path.is_file()) and job.get("source_url"):
            update_job(job_id, status="downloading", progress=12, current_step="Đang tải video & phụ đề từ nguồn")
            cookies_path = _resolve_cookies_path()
            source_path, sub_path, dl_meta = download_video(job["source_url"], job_dir, cookies_path=cookies_path)
            updates: dict[str, Any] = {"source_file_path": str(source_path)}
            if dl_meta.get("title") and (not job.get("title") or job["title"].startswith("http")):
                updates["title"] = dl_meta["title"]
            updates["metadata_json"] = json.dumps(dl_meta, ensure_ascii=False)
            update_job(job_id, **updates)

        if source_path is None or not source_path.is_file():
            raise FileNotFoundError("Không có file video nguồn để xử lý.")

        info = probe_media(source_path)
        update_job(job_id, status="transcribing", progress=30, current_step="Đang tách âm thanh & chép lời tiếng Trung")

        raw_segments: list[dict[str, Any]] = []
        if sub_path and sub_path.is_file():
            raw_segments = parse_srt_or_vtt(sub_path)

        if not raw_segments:
            wav_path = job_dir / "extracted_16k.wav"
            if info.has_audio:
                extract_audio(source_path, wav_path)
                raw_segments = transcribe_audio_zh(
                    audio_path=wav_path,
                    skill_text=skill_text,
                    api_key=api_key,
                    model=text_model,
                    duration_sec=info.duration_sec,
                )
            else:
                raw_segments = transcribe_audio_zh(
                    audio_path=wav_path,
                    skill_text=skill_text,
                    api_key="",
                    model=text_model,
                    duration_sec=info.duration_sec,
                )

        update_job(job_id, status="translating", progress=50, current_step="Đang dịch tiếng Trung -> tiếng Việt theo skill")
        vi_lines = translate_segments_zh_vi(
            segments=raw_segments,
            skill_text=skill_text,
            api_key=api_key,
            model=text_model,
        )

        with get_conn() as conn:
            conn.execute("DELETE FROM segments WHERE job_id = ?", (job_id,))
            for i, seg in enumerate(raw_segments):
                conn.execute(
                    """
                    INSERT INTO segments(job_id, idx, start_sec, end_sec, speaker, original_text, translated_text, needs_regen, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 1, 'pending')
                    """,
                    (
                        job_id,
                        i,
                        float(seg["start_sec"]),
                        float(seg["end_sec"]),
                        seg.get("speaker", ""),
                        seg.get("text", ""),
                        vi_lines[i] if i < len(vi_lines) else seg.get("text", ""),
                    ),
                )

        update_job(job_id, status="generating_audio", progress=70, current_step="Đang tạo giọng thuyết minh tiếng Việt")
        with get_conn() as conn:
            db_segs = [dict(r) for r in conn.execute("SELECT * FROM segments WHERE job_id = ? ORDER BY idx ASC", (job_id,)).fetchall()]
        _synthesize_segments(job_dir, db_segs, api_key, tts_model, gemini_voice, edge_voice)

        update_job(job_id, status="rendering", progress=88, current_step="Đang ghép audio, phụ đề và xuất MP4")
        with get_conn() as conn:
            final_segs = [dict(r) for r in conn.execute("SELECT * FROM segments WHERE job_id = ? ORDER BY idx ASC", (job_id,)).fetchall()]

        srt_path = generate_srt(final_segs, job_dir / "subtitles.srt")
        output_mp4 = job_dir / "output.mp4"
        mix_and_render_translated_video(
            video_path=source_path,
            segments=final_segs,
            srt_path=srt_path,
            output_mp4=output_mp4,
            duck_original_db=duck_db,
            burn_subtitles=burn_subtitles,
        )
        out_info = probe_media(output_mp4)
        if not out_info.has_video or out_info.duration_sec <= 0:
            raise RuntimeError("Video xuất ra không hợp lệ sau khi kiểm tra FFmpeg.")

        update_job(
            job_id,
            status="completed",
            progress=100,
            current_step="Hoàn thành",
            output_video_path=str(output_mp4),
            output_srt_path=str(srt_path),
            error_message="",
        )
    except AuthRequiredError as exc:
        update_job(
            job_id,
            status="needs_auth",
            current_step="Cần đăng nhập / cookies.txt",
            error_message=str(exc),
        )
    except Exception as exc:
        update_job(
            job_id,
            status="failed",
            current_step="Lỗi xử lý",
            error_message=f"{exc}\n{traceback.format_exc(limit=3)}",
        )


def rerender_translate_job(job_id: str) -> None:
    """Re-synthesize only edited segments (`needs_regen=1`) and re-render MP4."""
    job = get_job_full(job_id)
    if not job:
        return
    job_dir = JOBS_STORAGE_DIR / job_id
    try:
        config = job.get("config", {})
        api_key = resolve_gemini_api_key()
        tts_model = get_setting("gemini_tts_model", "gemini-2.5-flash-preview-tts")
        gemini_voice = config.get("voice") or get_setting("default_voice", "Kore")
        edge_voice = config.get("edge_voice") or get_setting("edge_tts_voice", "vi-VN-HoaiMyNeural")
        burn_subtitles = bool(config.get("burn_subtitles", get_setting("default_burn_subtitles", "true") == "true"))
        duck_db = float(config.get("duck_original_db") or get_setting("duck_original_db", "-14"))

        update_job(job_id, status="generating_audio", progress=60, current_step="Đang tạo lại tiếng cho các đoạn đã sửa")
        _synthesize_segments(job_dir, job["segments"], api_key, tts_model, gemini_voice, edge_voice)

        update_job(job_id, status="rendering", progress=85, current_step="Đang ghép lại MP4 và phụ đề")
        with get_conn() as conn:
            final_segs = [dict(r) for r in conn.execute("SELECT * FROM segments WHERE job_id = ? ORDER BY idx ASC", (job_id,)).fetchall()]
        srt_path = generate_srt(final_segs, job_dir / "subtitles.srt")
        output_mp4 = job_dir / "output.mp4"
        mix_and_render_translated_video(
            video_path=Path(job["source_file_path"]),
            segments=final_segs,
            srt_path=srt_path,
            output_mp4=output_mp4,
            duck_original_db=duck_db,
            burn_subtitles=burn_subtitles,
        )
        update_job(
            job_id,
            status="completed",
            progress=100,
            current_step="Đã cập nhật phiên bản mới",
            output_video_path=str(output_mp4),
            output_srt_path=str(srt_path),
            error_message="",
        )
    except Exception as exc:
        update_job(job_id, status="failed", current_step="Lỗi render lại", error_message=str(exc))


def run_ai_film_storyboard(job_id: str, auto_render: bool = False) -> None:
    """Execute Mode 2A Step 1: expand user idea/script into editable storyboard scenes."""
    job = get_job_full(job_id)
    if not job:
        return
    try:
        config = job.get("config", {})
        skill_text = snapshot_to_instruction_text(job.get("skill_snapshot_json", "[]"))
        api_key = resolve_gemini_api_key()
        text_model = get_setting("gemini_text_model", "gemini-2.5-flash")

        update_job(job_id, status="translating", progress=25, current_step="Đang lên kịch bản & phân cảnh AI")
        scenes = generate_storyboard(
            idea=config.get("idea", job["title"]),
            skill_text=skill_text,
            num_scenes=int(config.get("num_scenes", 4)),
            aspect_ratio=config.get("aspect_ratio", "16:9"),
            api_key=api_key,
            model=text_model,
        )
        with get_conn() as conn:
            conn.execute("DELETE FROM scenes WHERE job_id = ?", (job_id,))
            for i, sc in enumerate(scenes):
                conn.execute(
                    """
                    INSERT INTO scenes(job_id, idx, title, visual_prompt, narration_text, duration_sec, camera_motion, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'ready')
                    """,
                    (
                        job_id,
                        i,
                        sc["title"],
                        sc["visual_prompt"],
                        sc["narration_text"],
                        float(sc["duration_sec"]),
                        sc["camera_motion"],
                    ),
                )
        if auto_render:
            render_ai_film_job(job_id)
        else:
            update_job(
                job_id,
                status="awaiting_render",
                progress=45,
                current_step="Đã tạo phân cảnh — sẵn sàng chỉnh sửa hoặc Render MP4",
            )
    except Exception as exc:
        update_job(job_id, status="failed", current_step="Lỗi lên kịch bản", error_message=str(exc))


def render_ai_film_job(job_id: str) -> None:
    """Execute Mode 2A Step 2: generate scene images + Vietnamese voiceover + Ken Burns FFmpeg MP4."""
    job = get_job_full(job_id)
    if not job:
        return
    job_dir = JOBS_STORAGE_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    try:
        config = job.get("config", {})
        aspect_ratio = config.get("aspect_ratio", "16:9")
        width, height = (720, 1280) if aspect_ratio == "9:16" else (1280, 720)
        burn_subtitles = bool(config.get("burn_subtitles", True))
        api_key = resolve_gemini_api_key()
        image_model = get_setting("gemini_image_model", "imagen-3.0-generate-002")
        tts_model = get_setting("gemini_tts_model", "gemini-2.5-flash-preview-tts")
        gemini_voice = config.get("voice") or get_setting("default_voice", "Kore")
        edge_voice = config.get("edge_voice") or get_setting("edge_tts_voice", "vi-VN-HoaiMyNeural")

        scenes = job.get("scenes", [])
        if not scenes:
            raise ValueError("Chưa có phân cảnh nào để render.")

        update_job(job_id, status="generating_media", progress=55, current_step="Đang sinh hình ảnh phân cảnh & giọng đọc")
        srt_items: list[dict[str, Any]] = []
        cursor_sec = 0.0
        for sc in scenes:
            img_path = job_dir / f"scene_{sc['idx']}.png"
            generate_scene_image(
                prompt=sc["visual_prompt"],
                title=sc["title"],
                out_path=img_path,
                width=width,
                height=height,
                api_key=api_key,
                image_model=image_model,
                scene_idx=sc["idx"],
            )
            audio_path_str = ""
            dur = float(sc.get("duration_sec") or 4.5)
            if sc.get("narration_text", "").strip():
                aud = synthesize_speech_vi(
                    text=sc["narration_text"],
                    out_stem=job_dir / f"scene_audio_{sc['idx']}",
                    api_key=api_key,
                    tts_model=tts_model,
                    gemini_voice=gemini_voice,
                    edge_voice=edge_voice,
                )
                audio_path_str = str(aud)
                dur = max(dur, probe_media(aud).duration_sec + 0.4)

            with get_conn() as conn:
                conn.execute(
                    "UPDATE scenes SET image_path = ?, audio_path = ?, duration_sec = ?, status = 'done' WHERE id = ?",
                    (str(img_path), audio_path_str, dur, sc["id"]),
                )
            srt_items.append(
                {
                    "start_sec": cursor_sec,
                    "end_sec": cursor_sec + dur,
                    "narration_text": sc.get("narration_text", ""),
                }
            )
            cursor_sec += dur

        update_job(job_id, status="rendering", progress=85, current_step="Đang dựng phim ngắn MP4 (Ken Burns + Audio)")
        with get_conn() as conn:
            final_scenes = [dict(r) for r in conn.execute("SELECT * FROM scenes WHERE job_id = ? ORDER BY idx ASC", (job_id,)).fetchall()]
        srt_path = generate_srt(srt_items, job_dir / "subtitles.srt")
        output_mp4 = job_dir / "output.mp4"
        render_storyboard_film(
            scenes=final_scenes,
            srt_path=srt_path,
            output_mp4=output_mp4,
            width=width,
            height=height,
            burn_subtitles=burn_subtitles,
        )
        out_info = probe_media(output_mp4)
        if not out_info.has_video or out_info.duration_sec <= 0:
            raise RuntimeError("Không xuất được file MP4 hợp lệ.")

        update_job(
            job_id,
            status="completed",
            progress=100,
            current_step="Hoàn thành phim ngắn AI",
            output_video_path=str(output_mp4),
            output_srt_path=str(srt_path),
            error_message="",
        )
    except Exception as exc:
        update_job(job_id, status="failed", current_step="Lỗi render phim AI", error_message=str(exc))


def run_code_video_job(job_id: str) -> None:
    """Execute Mode 2B: generate runnable HyperFrames HTML/CSS/JS & Remotion code guided by downloaded skills."""
    job = get_job_full(job_id)
    if not job:
        return
    proj_dir = CODE_PROJECTS_DIR / job_id
    proj_dir.mkdir(parents=True, exist_ok=True)
    try:
        config = job.get("config", {})
        snapshot = job.get("skill_snapshot", [])
        skill_name = snapshot[0]["name"] if snapshot else "hyperframes"
        skill_text = snapshot_to_instruction_text(job.get("skill_snapshot_json", "[]"))
        api_key = resolve_gemini_api_key()
        text_model = get_setting("gemini_text_model", "gemini-2.5-flash")

        update_job(job_id, status="generating_media", progress=50, current_step=f"Đang sinh mã video theo skill {skill_name}")
        bundle = generate_code_video_bundle(
            idea=config.get("idea", job["title"]),
            skill_name=skill_name,
            skill_text=skill_text,
            aspect_ratio=config.get("aspect_ratio", "16:9"),
            duration_sec=int(config.get("duration_sec", 12)),
            api_key=api_key,
            model=text_model,
        )
        (proj_dir / "index.html").write_text(bundle["index_html"], encoding="utf-8")
        if bundle.get("remotion_tsx"):
            (proj_dir / "Composition.tsx").write_text(bundle["remotion_tsx"], encoding="utf-8")

        update_job(
            job_id,
            status="completed",
            progress=100,
            current_step="Hoàn thành dự án video code",
            code_project_dir=str(proj_dir),
            error_message="",
        )
    except Exception as exc:
        update_job(job_id, status="failed", current_step="Lỗi sinh video code", error_message=str(exc))
