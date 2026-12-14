"""Comprehensive backend & FFmpeg media pipeline tests for Muse AI Video Studio."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import config, db
from backend.main import app
from backend.services.media_tools import probe_media, trim_video
from backend.services.pipeline import (
    rerender_translate_job,
    run_ai_film_storyboard,
    run_code_video_job,
    run_translate_job,
)
from backend.services.skill_loader import sync_skills_from_disk
from backend.services.url_utils import UnsafeUrlError, detect_platform, extract_urls, validate_public_url

SAMPLE_SOURCE_MP4 = Path(r"d:\video\suon-non-rim-mat-ong-toi-ot.mp4")


@pytest.fixture()
def isolated_studio(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Isolate SQLite DB and storage directories per test."""
    test_db = tmp_path / "test_app.db"
    test_jobs_dir = tmp_path / "storage" / "jobs"
    test_code_dir = tmp_path / "storage" / "code_projects"
    test_cookies = tmp_path / "data" / "cookies.txt"
    test_jobs_dir.mkdir(parents=True, exist_ok=True)
    test_code_dir.mkdir(parents=True, exist_ok=True)

    db.set_db_path(test_db)
    monkeypatch.setattr("backend.config.JOBS_STORAGE_DIR", test_jobs_dir)
    monkeypatch.setattr("backend.services.pipeline.JOBS_STORAGE_DIR", test_jobs_dir)
    monkeypatch.setattr("backend.main.JOBS_STORAGE_DIR", test_jobs_dir)

    monkeypatch.setattr("backend.config.CODE_PROJECTS_DIR", test_code_dir)
    monkeypatch.setattr("backend.services.pipeline.CODE_PROJECTS_DIR", test_code_dir)

    monkeypatch.setattr("backend.config.COOKIES_PATH", test_cookies)
    monkeypatch.setattr("backend.services.pipeline.COOKIES_PATH", test_cookies)
    monkeypatch.setattr("backend.main.COOKIES_PATH", test_cookies)

    # Clear env GEMINI_API_KEY during tests so offline/deterministic fallbacks are verified cleanly
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    db.init_db()
    sync_skills_from_disk()
    return tmp_path


def test_url_extraction_and_ssrf_guard():
    snippet = "8.71 复制打开抖音，看看【美食作品】https://v.douyin.com/iRNB123/ 太香了！"
    urls = extract_urls(snippet)
    assert urls == ["https://v.douyin.com/iRNB123/"]
    assert detect_platform(urls[0]) == "douyin"
    assert validate_public_url(urls[0], resolve_dns=False) == "https://v.douyin.com/iRNB123/"

    for bad in ("http://127.0.0.1:8000/api/health", "http://localhost/admin", "file:///etc/passwd", "http://192.168.1.1"):
        with pytest.raises(UnsafeUrlError):
            validate_public_url(bad, resolve_dns=False)


def test_skills_discovery_crud_and_snapshot_isolation(isolated_studio: Path):
    client = TestClient(app)
    res = client.get("/api/skills")
    assert res.status_code == 200
    skills = res.json()
    slugs = {s["slug"] for s in skills}
    assert "zh-vi-translation" in slugs
    assert "ai-film-storyboard" in slugs
    assert any(s["source_type"] == "external" for s in skills)

    # Create a custom skill and update it
    created = client.post(
        "/api/skills",
        json={
            "name": "Custom Test Skill",
            "description": "Test desc",
            "category": "translation",
            "mode": "translate",
            "content": "Initial rule v1",
        },
    ).json()
    assert created["version"] == 1

    # Create a job capturing snapshot v1
    job = client.post(
        "/api/jobs/code-video",
        json={"idea": "Test snapshot isolation", "skill_ids": [created["slug"]]},
    ).json()
    assert job["skill_snapshot"][0]["content"] == "Initial rule v1"

    # Update skill to v2 -> existing job snapshot must remain v1 (BR-07)
    updated = client.put(f"/api/skills/{created['id']}", json={"content": "Updated rule v2"}).json()
    assert updated["version"] == 2
    job_after = client.get(f"/api/jobs/{job['id']}").json()
    assert job_after["skill_snapshot"][0]["content"] == "Initial rule v1"


def test_settings_masking_and_cookies(isolated_studio: Path):
    client = TestClient(app)
    client.put("/api/settings", json={"gemini_api_key": "AIzaSyTestSecretKey9876"})
    st = client.get("/api/settings").json()
    assert st["gemini_api_key"] == "***9876"
    assert st["gemini_api_key_configured"] == "true"
    assert "AIzaSyTestSecretKey9876" not in str(st)

    # Updating other settings with masked string must not overwrite real secret
    client.put("/api/settings", json={"gemini_api_key": "***9876", "default_voice": "Aoede"})
    assert db.get_setting("gemini_api_key") == "AIzaSyTestSecretKey9876"
    assert db.get_setting("default_voice") == "Aoede"

    ck = client.post("/api/settings/cookies", json={"content": "# Netscape HTTP Cookie File\n.bilibili.com\tTRUE\t/\tFALSE\t0\tSESSDATA\tabc"})
    assert ck.status_code == 200
    assert ck.json()["ok"] is True


def test_mode1_translate_pipeline_and_segment_rerender(isolated_studio: Path, monkeypatch: pytest.MonkeyPatch):
    assert SAMPLE_SOURCE_MP4.is_file(), f"Missing sample video at {SAMPLE_SOURCE_MP4}"
    monkeypatch.setattr("backend.main.submit_background", lambda fn, *a: None)

    short_clip = isolated_studio / "clip_6s.mp4"
    trim_video(SAMPLE_SOURCE_MP4, short_clip, max_seconds=6.0)
    clip_info = probe_media(short_clip)
    assert clip_info.has_video and clip_info.duration_sec >= 5.0

    client = TestClient(app)
    with short_clip.open("rb") as f:
        resp = client.post(
            "/api/jobs/translate/upload",
            files={"file": ("clip_6s.mp4", f, "video/mp4")},
            data={"title": "Test Translate Clip", "burn_subtitles": "true"},
        )
    assert resp.status_code == 200
    job_id = resp.json()["id"]

    # Run pipeline synchronously for deterministic test verification
    run_translate_job(job_id)

    job = client.get(f"/api/jobs/{job_id}").json()
    assert job["status"] == "completed", job.get("error_message")
    assert len(job["segments"]) >= 1

    out_mp4 = Path(job["output_video_path"])
    out_srt = Path(job["output_srt_path"])
    assert out_mp4.is_file() and out_mp4.stat().st_size > 10_000
    assert out_srt.is_file() and "-->" in out_srt.read_text(encoding="utf-8")

    out_info = probe_media(out_mp4)
    assert out_info.has_video and out_info.has_audio and out_info.duration_sec >= 4.0

    # Edit first segment and selectively re-render
    first_seg_id = job["segments"][0]["id"]
    edited_text = "Đây là câu thuyết minh đã chỉnh sửa bằng tay trên web."
    upd = client.put(f"/api/jobs/{job_id}/segments/{first_seg_id}", json={"translated_text": edited_text})
    assert upd.status_code == 200
    assert upd.json()["needs_regen"] == 1

    rerender_translate_job(job_id)
    job2 = client.get(f"/api/jobs/{job_id}").json()
    assert job2["status"] == "completed", job2.get("error_message")
    assert job2["segments"][0]["needs_regen"] == 0
    assert edited_text in out_srt.read_text(encoding="utf-8")

    # Media endpoint streams MP4 & SRT
    assert client.get(f"/api/media/{job_id}/output.mp4").status_code == 200
    assert edited_text in client.get(f"/api/media/{job_id}/subtitles.srt").text


def test_mode2_ai_film_pipeline_and_render(isolated_studio: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("backend.main.submit_background", lambda fn, *a: None)
    client = TestClient(app)

    res = client.post(
        "/api/jobs/ai-film",
        json={
            "idea": "Một phi hành gia bước vào khu vườn phát sáng trên Sao Hỏa. Anh nghe thấy tiếng gió hát giữa những tán cây pha lê.",
            "aspect_ratio": "16:9",
            "num_scenes": 2,
            "auto_render": True,
        },
    )
    assert res.status_code == 200
    job_id = res.json()["id"]

    run_ai_film_storyboard(job_id, auto_render=True)
    job = client.get(f"/api/jobs/{job_id}").json()
    assert job["status"] == "completed", job.get("error_message")
    assert len(job["scenes"]) == 2
    for sc in job["scenes"]:
        assert Path(sc["image_path"]).is_file()

    out_mp4 = Path(job["output_video_path"])
    assert out_mp4.is_file() and out_mp4.stat().st_size > 10_000
    info = probe_media(out_mp4)
    assert info.has_video and info.has_audio and info.duration_sec >= 5.0


def test_mode2_code_video_and_muse_submit(isolated_studio: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("backend.main.submit_background", lambda fn, *a: None)
    client = TestClient(app)

    skills = client.get("/api/skills?source_type=external").json()
    assert len(skills) >= 1
    chosen_slug = skills[0]["slug"]

    muse_resp = client.post(
        "/api/muse/submit",
        json={
            "mode": "code_video",
            "idea": "3 lợi ích khi dùng Muse AI Studio\nTự động dịch video Trung Việt\nDựng phim AI từ kịch bản",
            "aspect_ratio": "16:9",
            "duration_sec": 10,
            "skill_slugs": [chosen_slug],
        },
    )
    assert muse_resp.status_code == 200
    payload = muse_resp.json()
    job_id = payload["job_id"]

    run_code_video_job(job_id)
    preview = client.get(f"/api/jobs/{job_id}/code-preview")
    assert preview.status_code == 200
    assert "<div class=\"stage\"" in preview.text
