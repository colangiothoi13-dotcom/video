"""Media probing, yt-dlp downloading, subtitle generation, and FFmpeg video/audio rendering."""
from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import yt_dlp


class AuthRequiredError(RuntimeError):
    """Raised when a video source requires login cookies or authentication."""


class MediaProcessingError(RuntimeError):
    """Raised when FFmpeg or yt-dlp fails unrecoverably."""


@dataclass
class MediaInfo:
    duration_sec: float
    width: int
    height: int
    has_video: bool
    has_audio: bool
    raw_info: str = ""


def get_ffmpeg_exe() -> str:
    """Resolve system ffmpeg or bundled imageio-ffmpeg binary."""
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def _run_ffmpeg(args: list[str], timeout: int = 600) -> subprocess.CompletedProcess[str]:
    exe = get_ffmpeg_exe()
    cmd = [exe, *args]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if proc.returncode != 0:
        raise MediaProcessingError(
            f"FFmpeg failed (code {proc.returncode}): {proc.stderr[-1000:]}"
        )
    return proc


def probe_media(path: str | Path) -> MediaInfo:
    """Inspect duration, resolution, and streams using `ffmpeg -i` (no separate ffprobe needed)."""
    target = Path(path)
    if not target.is_file():
        raise FileNotFoundError(f"Media file not found: {target}")
    exe = get_ffmpeg_exe()
    proc = subprocess.run(
        [exe, "-hide_banner", "-i", str(target)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    info = proc.stderr or proc.stdout or ""
    duration_sec = 0.0
    dur_m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", info)
    if dur_m:
        h, m, s = int(dur_m.group(1)), int(dur_m.group(2)), float(dur_m.group(3))
        duration_sec = h * 3600 + m * 60 + s

    width, height = 0, 0
    res_m = re.search(r"Video:.*?,\s*(\d{2,5})x(\d{2,5})", info)
    if res_m:
        width, height = int(res_m.group(1)), int(res_m.group(2))

    has_video = "Video:" in info
    has_audio = "Audio:" in info
    return MediaInfo(
        duration_sec=round(duration_sec, 3),
        width=width,
        height=height,
        has_video=has_video,
        has_audio=has_audio,
        raw_info=info,
    )


def _is_auth_error(msg: str) -> bool:
    lowered = msg.lower()
    markers = (
        "sign in",
        "login",
        "logged in",
        "cookies",
        "403",
        "401",
        "captcha",
        "verify",
        "fresh cookies",
        "private video",
        "members-only",
    )
    return any(m in lowered for m in markers)


def analyze_url(url: str, cookies_path: str | None = None) -> dict[str, Any]:
    """Fetch metadata via yt-dlp without downloading the media file."""
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        "extract_flat": False,
    }
    if cookies_path and Path(cookies_path).is_file():
        opts["cookiefile"] = cookies_path

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as exc:
        msg = str(exc)
        if _is_auth_error(msg):
            raise AuthRequiredError(
                f"Nguồn yêu cầu đăng nhập / cookies để truy cập: {msg}"
            ) from exc
        raise MediaProcessingError(f"Không phân tích được link: {msg}") from exc

    subtitles = list((info.get("subtitles") or {}).keys())
    auto_subs = list((info.get("automatic_captions") or {}).keys())
    return {
        "id": info.get("id") or "",
        "title": info.get("title") or "Video không tiêu đề",
        "uploader": info.get("uploader") or info.get("channel") or "",
        "duration_sec": float(info.get("duration") or 0.0),
        "thumbnail": info.get("thumbnail") or "",
        "webpage_url": info.get("webpage_url") or url,
        "extractor": info.get("extractor_key") or info.get("extractor") or "",
        "subtitles": subtitles,
        "automatic_captions": auto_subs,
    }


def download_video(
    url: str,
    out_dir: str | Path,
    cookies_path: str | None = None,
) -> tuple[Path, Path | None, dict[str, Any]]:
    """Download video (max 1080p MP4) and Chinese subtitles if available."""
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    out_tmpl = str(target_dir / "source.%(ext)s")

    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "format": "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best[height<=1080]/best",
        "merge_output_format": "mp4",
        "ffmpeg_location": get_ffmpeg_exe(),
        "outtmpl": out_tmpl,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["zh", "zh-Hans", "zh-Hant", "zh-CN", "zh-TW", "en"],
        "subtitlesformat": "srt/vtt/best",
    }
    if cookies_path and Path(cookies_path).is_file():
        opts["cookiefile"] = cookies_path

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except yt_dlp.utils.DownloadError as exc:
        msg = str(exc)
        if _is_auth_error(msg):
            raise AuthRequiredError(
                f"Nền tảng yêu cầu đăng nhập / cookies.txt: {msg}"
            ) from exc
        raise MediaProcessingError(f"Tải video thất bại: {msg}") from exc

    video_path = target_dir / "source.mp4"
    if not video_path.is_file():
        candidates = [
            p
            for p in target_dir.glob("source.*")
            if p.suffix.lower() in (".mp4", ".mkv", ".webm", ".mov")
        ]
        if not candidates:
            raise MediaProcessingError("yt-dlp không xuất ra file video hợp lệ.")
        raw_vid = candidates[0]
        if raw_vid.suffix.lower() != ".mp4":
            _run_ffmpeg(["-y", "-i", str(raw_vid), "-c:v", "libx264", "-c:a", "aac", str(video_path)])
        else:
            video_path = raw_vid

    sub_candidates = sorted(target_dir.glob("source*.srt")) + sorted(target_dir.glob("source*.vtt"))
    sub_path = sub_candidates[0] if sub_candidates else None
    meta = {
        "id": info.get("id") or "",
        "title": info.get("title") or "Video",
        "uploader": info.get("uploader") or "",
        "duration_sec": float(info.get("duration") or 0.0),
        "webpage_url": info.get("webpage_url") or url,
    }
    return video_path, sub_path, meta


def extract_audio(video_path: str | Path, wav_path: str | Path) -> Path:
    """Extract 16kHz mono WAV audio from a video file."""
    out = Path(wav_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    _run_ffmpeg(
        [
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(out),
        ]
    )
    return out


def trim_video(video_path: str | Path, out_path: str | Path, max_seconds: float) -> Path:
    """Create a clipped sample of a video (useful for fast preview/tests)."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    _run_ffmpeg(
        [
            "-y",
            "-i",
            str(video_path),
            "-t",
            f"{max_seconds:.2f}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-c:a",
            "aac",
            str(out),
        ]
    )
    return out


def _fmt_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    h = ms_total // 3_600_000
    ms_total %= 3_600_000
    m = ms_total // 60_000
    ms_total %= 60_000
    s = ms_total // 1000
    ms = ms_total % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def generate_srt(items: list[dict[str, Any]], srt_path: str | Path) -> Path:
    """Write UTF-8 SRT file from segments or scenes."""
    out = Path(srt_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    idx = 1
    for item in items:
        text = (item.get("translated_text") or item.get("narration_text") or "").strip()
        if not text:
            continue
        start = float(item.get("start_sec", 0.0))
        end = max(start + 0.3, float(item.get("end_sec", start + 3.0)))
        lines.append(f"{idx}\n{_fmt_srt_time(start)} --> {_fmt_srt_time(end)}\n{text}\n")
        idx += 1
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def parse_srt_or_vtt(sub_path: str | Path) -> list[dict[str, Any]]:
    """Parse SRT/VTT subtitle file into segment dicts."""
    raw = Path(sub_path).read_text(encoding="utf-8", errors="replace")
    time_re = re.compile(
        r"(\d{1,2}:)?(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*(\d{1,2}:)?(\d{2}):(\d{2})[.,](\d{3})"
    )

    def to_sec(h_str: str | None, m_str: str, s_str: str, ms_str: str) -> float:
        h = int(h_str.rstrip(":")) if h_str else 0
        return h * 3600 + int(m_str) * 60 + int(s_str) + int(ms_str) / 1000.0

    segments: list[dict[str, Any]] = []
    blocks = re.split(r"\r?\n\s*\r?\n", raw.strip())
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        t_idx = next((i for i, ln in enumerate(lines) if time_re.search(ln)), None)
        if t_idx is None:
            continue
        m = time_re.search(lines[t_idx])
        assert m is not None
        start_sec = to_sec(m.group(1), m.group(2), m.group(3), m.group(4))
        end_sec = to_sec(m.group(5), m.group(6), m.group(7), m.group(8))
        text_lines = [re.sub(r"<[^>]+>", "", ln) for ln in lines[t_idx + 1 :]]
        text = " ".join(t for t in text_lines if t).strip()
        if text:
            segments.append(
                {
                    "start_sec": round(start_sec, 3),
                    "end_sec": round(max(end_sec, start_sec + 0.5), 3),
                    "speaker": "",
                    "text": text,
                }
            )
    return segments


def _escape_ffmpeg_filter_path(path: Path) -> str:
    """Escape Windows/POSIX path for FFmpeg subtitles filter."""
    s = path.resolve().as_posix()
    return s.replace(":", "\\:")


def mix_and_render_translated_video(
    video_path: str | Path,
    segments: list[dict[str, Any]],
    srt_path: str | Path | None,
    output_mp4: str | Path,
    duck_original_db: float = -14.0,
    burn_subtitles: bool = True,
) -> Path:
    """Duck original audio, overlay timestamped Vietnamese TTS clips, optionally burn SRT."""
    src = Path(video_path)
    out = Path(output_mp4)
    out.parent.mkdir(parents=True, exist_ok=True)
    src_info = probe_media(src)

    valid_segs = [
        s for s in segments if s.get("audio_path") and Path(s["audio_path"]).is_file()
    ]

    cmd: list[str] = ["-y", "-i", str(src)]
    for seg in valid_segs:
        cmd.extend(["-i", str(seg["audio_path"])])

    filter_parts: list[str] = []
    # Video stream: optionally burn subtitles
    if burn_subtitles and srt_path and Path(srt_path).is_file() and Path(srt_path).read_text(encoding="utf-8").strip():
        escaped_srt = _escape_ffmpeg_filter_path(Path(srt_path))
        filter_parts.append(
            f"[0:v]subtitles='{escaped_srt}':force_style='Fontsize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,MarginV=24'[vout]"
        )
        v_map = "[vout]"
    else:
        v_map = "0:v"

    # Audio mixing
    audio_labels: list[str] = []
    if src_info.has_audio:
        filter_parts.append(f"[0:a]volume={duck_original_db}dB[orig_ducked]")
        audio_labels.append("[orig_ducked]")
    elif valid_segs:
        dur = max(1.0, src_info.duration_sec)
        filter_parts.append(f"anullsrc=r=44100:cl=stereo:d={dur:.2f}[silence_base]")
        audio_labels.append("[silence_base]")

    for idx, seg in enumerate(valid_segs, start=1):
        delay_ms = max(0, int(round(float(seg.get("start_sec", 0.0)) * 1000)))
        slot_dur = max(0.5, float(seg.get("end_sec", 0.0)) - float(seg.get("start_sec", 0.0)))
        audio_dur = float(seg.get("audio_duration_sec") or 0.0)
        tempo_filter = ""
        if audio_dur > slot_dur * 1.15 and slot_dur > 0.4:
            ratio = min(1.35, max(1.0, audio_dur / slot_dur))
            tempo_filter = f"atempo={ratio:.2f},"
        label = f"[dub_{idx}]"
        filter_parts.append(
            f"[{idx}:a]{tempo_filter}aresample=44100,aformat=channel_layouts=stereo,adelay={delay_ms}|{delay_ms}{label}"
        )
        audio_labels.append(label)

    if len(audio_labels) > 1:
        joined = "".join(audio_labels)
        filter_parts.append(
            f"{joined}amix=inputs={len(audio_labels)}:duration=first:dropout_transition=0:normalize=0[aout]"
        )
        a_map = "[aout]"
    elif len(audio_labels) == 1:
        a_map = audio_labels[0]
    else:
        a_map = "0:a"

    if filter_parts:
        cmd.extend(["-filter_complex", ";".join(filter_parts)])

    cmd.extend(["-map", v_map])
    if src_info.has_audio or valid_segs:
        cmd.extend(["-map", a_map])
    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            str(out),
        ]
    )
    _run_ffmpeg(cmd, timeout=900)
    return out


def render_storyboard_film(
    scenes: list[dict[str, Any]],
    srt_path: str | Path | None,
    output_mp4: str | Path,
    width: int = 1280,
    height: int = 720,
    fps: int = 24,
    burn_subtitles: bool = True,
) -> Path:
    """Render AI short film scenes with Ken Burns motion + Vietnamese narration into MP4."""
    out = Path(output_mp4)
    out.parent.mkdir(parents=True, exist_ok=True)
    work_dir = out.parent / "_scene_clips"
    work_dir.mkdir(parents=True, exist_ok=True)

    clip_paths: list[Path] = []
    for i, scene in enumerate(scenes):
        img = Path(scene["image_path"])
        audio = Path(scene["audio_path"]) if scene.get("audio_path") else None
        has_audio = audio is not None and audio.is_file()
        audio_dur = probe_media(audio).duration_sec if has_audio else 0.0
        dur = max(float(scene.get("duration_sec") or 4.0), audio_dur + 0.4, 2.0)
        frames = max(24, int(round(dur * fps)))

        motion = scene.get("camera_motion", "zoom_in")
        if motion == "zoom_out":
            zoom_expr = f"max(1.0,1.18-0.18*(on/{frames}))"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"
        elif motion == "pan_left":
            zoom_expr = "1.12"
            x_expr = f"(iw-iw/zoom)*(1-on/{frames})"
            y_expr = "ih/2-(ih/zoom/2)"
        elif motion == "pan_right":
            zoom_expr = "1.12"
            x_expr = f"(iw-iw/zoom)*(on/{frames})"
            y_expr = "ih/2-(ih/zoom/2)"
        elif motion == "static":
            zoom_expr = "1.0"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"
        else:  # zoom_in
            zoom_expr = f"min(1.18,1.0+0.18*(on/{frames}))"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"

        clip_out = work_dir / f"clip_{i:03d}.mp4"
        vf = (
            f"scale={width * 2}:{height * 2}:force_original_aspect_ratio=increase,"
            f"crop={width * 2}:{height * 2},"
            f"zoompan=z='{zoom_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={width}x{height}:fps={fps},"
            f"format=yuv420p"
        )
        cmd: list[str] = ["-y", "-loop", "1", "-t", f"{dur:.2f}", "-i", str(img)]
        if has_audio:
            cmd.extend(["-i", str(audio)])
        else:
            cmd.extend(["-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anullsrc=r=44100:cl=stereo"])

        cmd.extend(
            [
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-c:a",
                "aac",
                "-ar",
                "44100",
                "-ac",
                "2",
                "-t",
                f"{dur:.2f}",
                str(clip_out),
            ]
        )
        _run_ffmpeg(cmd, timeout=300)
        clip_paths.append(clip_out)

    concat_list = work_dir / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in clip_paths),
        encoding="utf-8",
    )
    merged = work_dir / "merged.mp4"
    _run_ffmpeg(
        [
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-c:a",
            "aac",
            str(merged),
        ]
    )

    if burn_subtitles and srt_path and Path(srt_path).is_file() and Path(srt_path).read_text(encoding="utf-8").strip():
        escaped_srt = _escape_ffmpeg_filter_path(Path(srt_path))
        _run_ffmpeg(
            [
                "-y",
                "-i",
                str(merged),
                "-vf",
                f"subtitles='{escaped_srt}':force_style='Fontsize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,MarginV=24'",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-c:a",
                "copy",
                str(out),
            ]
        )
    else:
        shutil.copyfile(merged, out)

    return out
