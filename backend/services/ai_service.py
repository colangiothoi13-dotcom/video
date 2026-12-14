"""Gemini API integrations + free local/offline fallbacks (edge-tts, Pillow, HTML5 motion template)."""
from __future__ import annotations

import asyncio
import json
import os
import re
import textwrap
import wave
from pathlib import Path
from typing import Any

import edge_tts
from google import genai
from google.genai import types
from PIL import Image, ImageDraw, ImageFont

from backend.db import get_setting


def resolve_gemini_api_key(override_key: str | None = None) -> str:
    if override_key and override_key.strip() and not override_key.startswith("***"):
        return override_key.strip()
    db_key = get_setting("gemini_api_key", "")
    if db_key and not db_key.startswith("***"):
        return db_key.strip()
    return os.environ.get("GEMINI_API_KEY", "").strip()


def _parse_json_payload(raw: str) -> Any:
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()
    return json.loads(text)


def transcribe_audio_zh(
    audio_path: Path,
    skill_text: str,
    api_key: str,
    model: str = "gemini-2.5-flash",
    duration_sec: float = 0.0,
) -> list[dict[str, Any]]:
    """Transcribe Chinese audio with timestamps via Gemini, or return safe fallback segment if no key."""
    if not api_key:
        dur = max(4.0, min(15.0, duration_sec or 8.0))
        return [
            {
                "start_sec": 0.0,
                "end_sec": round(dur / 2, 2),
                "speaker": "Người dẫn",
                "text": "这是一段示例视频，请配置 GEMINI_API_KEY 以自动识别完整中文语音。",
            },
            {
                "start_sec": round(dur / 2, 2),
                "end_sec": round(dur, 2),
                "speaker": "Người dẫn",
                "text": "您也可以直接在网页中编辑字幕并重新生成中文或越南语配音。",
            },
        ]

    client = genai.Client(api_key=api_key)
    uploaded = client.files.upload(file=str(audio_path))
    try:
        prompt = (
            "Nghe tệp âm thanh tiếng Trung đính kèm và trích xuất lời thoại theo từng câu ngắn (3-12 giây/đoạn).\n"
            "Trả về DUY NHẤT một mảng JSON hợp lệ theo cấu trúc:\n"
            '[{"start_sec": 0.0, "end_sec": 4.2, "speaker": "Người dẫn", "text": "..."}]\n'
            "Không bịa lời ở đoạn chỉ có nhạc nền.\n"
        )
        if skill_text:
            prompt += f"\nHướng dẫn skill áp dụng:\n{skill_text[:4000]}\n"

        response = client.models.generate_content(
            model=model,
            contents=[uploaded, prompt],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        data = _parse_json_payload(response.text or "[]")
        if not isinstance(data, list):
            raise ValueError("Gemini transcription did not return a JSON list")
        cleaned: list[dict[str, Any]] = []
        for item in data:
            text = str(item.get("text") or "").strip()
            if not text:
                continue
            start = max(0.0, float(item.get("start_sec") or 0.0))
            end = max(start + 0.5, float(item.get("end_sec") or start + 3.0))
            cleaned.append(
                {
                    "start_sec": round(start, 3),
                    "end_sec": round(end, 3),
                    "speaker": str(item.get("speaker") or ""),
                    "text": text,
                }
            )
        return cleaned
    finally:
        try:
            client.files.delete(name=uploaded.name)
        except Exception:
            pass


def translate_segments_zh_vi(
    segments: list[dict[str, Any]],
    skill_text: str,
    api_key: str,
    model: str = "gemini-2.5-flash",
) -> list[str]:
    """Translate Chinese segments into natural Vietnamese dubbing script."""
    if not segments:
        return []

    if not api_key:
        # Offline deterministic fallback when user hasn't entered GEMINI_API_KEY yet
        out: list[str] = []
        for idx, seg in enumerate(segments, start=1):
            orig = seg.get("text") or seg.get("original_text") or ""
            if "示例视频" in orig:
                out.append("Đây là đoạn video mẫu. Hãy nhập GEMINI API KEY trong Cài đặt để tự động chép lời và dịch chuẩn xác.")
            elif "编辑字幕" in orig:
                out.append("Bạn cũng có thể sửa trực tiếp từng câu thoại ngay trên web rồi bấm xuất lại video.")
            else:
                out.append(f"[Bản dịch mẫu đoạn {idx} — cần Gemini API Key để dịch AI]: {orig[:80]}")
        return out

    client = genai.Client(api_key=api_key)
    payload = [
        {
            "idx": i,
            "start_sec": seg.get("start_sec", 0.0),
            "end_sec": seg.get("end_sec", 3.0),
            "speaker": seg.get("speaker", ""),
            "text": seg.get("text") or seg.get("original_text") or "",
        }
        for i, seg in enumerate(segments)
    ]
    prompt = (
        "Dịch toàn bộ các đoạn thoại tiếng Trung sau sang tiếng Việt tự nhiên để đọc thuyết minh video.\n"
        "Giữ nguyên thứ tự và số lượng phần tử. Mỗi câu dịch cần gọn gàng để đọc khớp khoảng thời lượng end_sec - start_sec.\n"
        "Trả về DUY NHẤT mảng JSON dạng: [{\"idx\": 0, \"vi\": \"...\"}].\n"
    )
    if skill_text:
        prompt += f"\nHướng dẫn skill dịch & thuyết minh:\n{skill_text[:4500]}\n"
    prompt += f"\nDữ liệu đầu vào:\n{json.dumps(payload, ensure_ascii=False)}"

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    parsed = _parse_json_payload(response.text or "[]")
    by_idx = {int(item["idx"]): str(item.get("vi") or "").strip() for item in parsed if isinstance(item, dict) and "idx" in item}
    return [by_idx.get(i) or str(seg.get("text") or "") for i, seg in enumerate(segments)]


def _write_silence_wav(path: Path, duration_sec: float = 2.0, sample_rate: int = 24000) -> None:
    """Last-resort silent WAV fallback if network is unavailable for edge-tts."""
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = max(1, int(duration_sec * sample_rate))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * frames)


def _write_pcm_as_wav(pcm_bytes: bytes, path: Path, sample_rate: int = 24000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)


async def _run_edge_tts(text: str, out_mp3: Path, voice: str) -> None:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(text, voice=voice)
    await communicate.save(str(out_mp3))


def synthesize_speech_vi(
    text: str,
    out_stem: Path,
    api_key: str,
    tts_model: str = "gemini-2.5-flash-preview-tts",
    gemini_voice: str = "Kore",
    edge_voice: str = "vi-VN-HoaiMyNeural",
) -> Path:
    """Synthesize Vietnamese speech using Gemini TTS (if key set), falling back to edge-tts."""
    clean_text = re.sub(r"[\*#\[\]]+", " ", text).strip() or "Xin chào."

    if api_key:
        try:
            client = genai.Client(api_key=api_key)
            resp = client.models.generate_content(
                model=tts_model,
                contents=f"Đọc đoạn thuyết minh tiếng Việt sau bằng giọng tự nhiên, rõ ràng:\n{clean_text}",
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=gemini_voice)
                        )
                    ),
                ),
            )
            candidates = getattr(resp, "candidates", None) or []
            for cand in candidates:
                for part in getattr(cand.content, "parts", []) or []:
                    inline = getattr(part, "inline_data", None)
                    if inline and getattr(inline, "data", None):
                        wav_path = out_stem.with_suffix(".wav")
                        _write_pcm_as_wav(inline.data, wav_path)
                        return wav_path
        except Exception:
            # Fall back smoothly to free edge-tts so a TTS quota/model hiccup never stalls the job
            pass

    mp3_path = out_stem.with_suffix(".mp3")
    try:
        asyncio.run(_run_edge_tts(clean_text, mp3_path, edge_voice))
        if mp3_path.is_file() and mp3_path.stat().st_size > 0:
            return mp3_path
    except Exception:
        pass

    wav_fallback = out_stem.with_suffix(".wav")
    est_dur = max(1.5, min(10.0, len(clean_text) / 14.0))
    _write_silence_wav(wav_fallback, duration_sec=est_dur)
    return wav_fallback


def generate_storyboard(
    idea: str,
    skill_text: str,
    num_scenes: int,
    aspect_ratio: str,
    api_key: str,
    model: str = "gemini-2.5-flash",
) -> list[dict[str, Any]]:
    """Expand a user idea/script into structured AI short-film scenes."""
    num_scenes = max(2, min(12, num_scenes))

    if not api_key:
        motions = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
        scenes: list[dict[str, Any]] = []
        sentences = [s.strip() for s in re.split(r"[.!?。\n]+", idea) if s.strip()]
        for i in range(num_scenes):
            snippet = sentences[i % len(sentences)] if sentences else idea[:80]
            scenes.append(
                {
                    "title": f"Cảnh {i + 1}",
                    "visual_prompt": f"Cinematic film still, atmospheric lighting, ultra detailed illustration of: {snippet} ({aspect_ratio}, no text)",
                    "narration_text": snippet if i < len(sentences) else f"Phân cảnh {i + 1}: {snippet}",
                    "duration_sec": 4.5,
                    "camera_motion": motions[i % len(motions)],
                }
            )
        return scenes

    client = genai.Client(api_key=api_key)
    prompt = (
        f"Bạn là đạo diễn phim ngắn AI. Hãy chuyển ý tưởng/kịch bản dưới đây thành đúng {num_scenes} phân cảnh (tỉ lệ khung hình {aspect_ratio}).\n"
        "Trả về DUY NHẤT mảng JSON hợp lệ, mỗi phần tử gồm:\n"
        '{"title": "...", "visual_prompt": "mô tả ảnh chi tiết bằng tiếng Anh, không chứa chữ", "narration_text": "lời dẫn tiếng Việt", "duration_sec": 5.0, "camera_motion": "zoom_in|zoom_out|pan_left|pan_right|static"}\n'
    )
    if skill_text:
        prompt += f"\nHướng dẫn skill phân cảnh:\n{skill_text[:4500]}\n"
    prompt += f"\nÝ tưởng / Kịch bản gốc:\n{idea}"

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    parsed = _parse_json_payload(response.text or "[]")
    if not isinstance(parsed, list) or not parsed:
        raise ValueError("Gemini không trả về danh sách phân cảnh hợp lệ")
    valid_motions = {"zoom_in", "zoom_out", "pan_left", "pan_right", "static"}
    result: list[dict[str, Any]] = []
    for i, item in enumerate(parsed[:num_scenes]):
        motion = str(item.get("camera_motion") or "zoom_in")
        if motion not in valid_motions:
            motion = "zoom_in"
        result.append(
            {
                "title": str(item.get("title") or f"Cảnh {i + 1}"),
                "visual_prompt": str(item.get("visual_prompt") or idea),
                "narration_text": str(item.get("narration_text") or ""),
                "duration_sec": max(2.5, min(15.0, float(item.get("duration_sec") or 5.0))),
                "camera_motion": motion,
            }
        )
    return result


def _render_fallback_scene_card(
    title: str,
    prompt_text: str,
    out_path: Path,
    width: int,
    height: int,
    scene_idx: int,
) -> Path:
    """Render a clean cinematic gradient storyboard frame via Pillow when image API is unavailable."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    palettes = [
        ((16, 24, 48), (67, 56, 202)),
        ((24, 24, 37), (14, 116, 144)),
        ((39, 20, 48), (190, 24, 93)),
        ((15, 36, 32), (13, 148, 136)),
    ]
    c1, c2 = palettes[scene_idx % len(palettes)]
    img = Image.new("RGB", (width, height), c1)
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Subtle cinematic frame border & accent glow circle
    pad = max(28, width // 24)
    draw.rectangle([pad, pad, width - pad, height - pad], outline=(255, 255, 255), width=2)
    font_lg = ImageFont.load_default(size=max(24, width // 28))
    font_sm = ImageFont.load_default(size=max(16, width // 46))

    draw.text((pad + 24, pad + 24), title, fill=(255, 255, 255), font=font_lg)
    wrapped = textwrap.fill(prompt_text[:220], width=max(28, width // 22))
    draw.text((pad + 24, height // 2 - 40), wrapped, fill=(226, 232, 240), font=font_sm)
    draw.text((pad + 24, height - pad - 36), "Muse AI Storyboard Frame", fill=(148, 163, 184), font=font_sm)
    img.save(out_path, format="PNG")
    return out_path


def generate_scene_image(
    prompt: str,
    title: str,
    out_path: Path,
    width: int,
    height: int,
    api_key: str,
    image_model: str = "imagen-3.0-generate-002",
    scene_idx: int = 0,
) -> Path:
    """Generate a scene image via Gemini/Imagen API, or fallback to stylized Pillow frame."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    aspect_ratio = "9:16" if height > width else "16:9"

    if api_key:
        try:
            client = genai.Client(api_key=api_key)
            resp = client.models.generate_images(
                model=image_model,
                prompt=prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio=aspect_ratio,
                    output_mime_type="image/png",
                ),
            )
            generated = getattr(resp, "generated_images", None) or []
            if generated and getattr(generated[0].image, "image_bytes", None):
                out_path.write_bytes(generated[0].image.image_bytes)
                return out_path
        except Exception:
            pass

    return _render_fallback_scene_card(title, prompt, out_path, width, height, scene_idx)


def generate_code_video_bundle(
    idea: str,
    skill_name: str,
    skill_text: str,
    aspect_ratio: str,
    duration_sec: int,
    api_key: str,
    model: str = "gemini-2.5-flash",
) -> dict[str, str]:
    """Generate runnable HyperFrames-style HTML/CSS/JS motion video (and optional Remotion TSX)."""
    width, height = (720, 1280) if aspect_ratio == "9:16" else (1280, 720)
    duration_sec = max(5, min(60, duration_sec))

    if api_key:
        try:
            client = genai.Client(api_key=api_key)
            prompt = (
                f"Hãy tạo một video đồ họa chuyển động (motion graphics) hoàn chỉnh chạy trực tiếp trên trình duyệt dưới dạng 1 file HTML5/CSS3/JS tự chứa (không cần CDN ngoài nếu không cần thiết), kích thước khung hình {width}x{height}, thời lượng {duration_sec} giây, có timeline chạy mượt và nút Play/Pause/Replay.\n"
                f"Áp dụng chặt chẽ phong cách và quy trình từ skill '{skill_name}':\n{skill_text[:6000]}\n\n"
                f"Ý tưởng video:\n{idea}\n\n"
                "Trả về DUY NHẤT JSON: {\"index_html\": \"<!doctype html>...\", \"remotion_tsx\": \"...\"}"
            )
            resp = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            parsed = _parse_json_payload(resp.text or "{}")
            html = str(parsed.get("index_html") or "").strip()
            if "<html" in html.lower() or "<!doctype" in html.lower():
                return {
                    "index_html": html,
                    "remotion_tsx": str(parsed.get("remotion_tsx") or ""),
                }
        except Exception:
            pass

    # Clean, rich built-in animated HTML5/CSS/JS motion-graphics fallback
    safe_title = re.sub(r"[<>]", "", idea.splitlines()[0] if idea.strip() else "AI Motion Video")[:90]
    bullets = [ln.strip(" -•*") for ln in idea.splitlines() if ln.strip()][:4]
    if not bullets:
        bullets = [safe_title, "Generated with Muse Video Studio", f"Skill: {skill_name}"]
    bullets_json = json.dumps(bullets, ensure_ascii=False)

    index_html = f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>{safe_title}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: #070b14;
      color: #f8fafc;
      font-family: system-ui, -apple-system, 'Segoe UI', sans-serif;
      display: grid;
      place-items: center;
      min-height: 100vh;
      overflow: hidden;
    }}
    .stage {{
      position: relative;
      width: min(96vw, {width}px);
      aspect-ratio: {width} / {height};
      background: radial-gradient(circle at 20% 20%, #312e81 0%, #0f172a 55%, #020617 100%);
      border-radius: 18px;
      overflow: hidden;
      box-shadow: 0 25px 60px rgba(0,0,0,0.65);
      border: 1px solid rgba(148,163,184,0.2);
    }}
    .orb {{
      position: absolute;
      width: 42%;
      aspect-ratio: 1;
      border-radius: 999px;
      background: radial-gradient(circle, rgba(56,189,248,0.35), transparent 70%);
      filter: blur(24px);
      animation: drift {duration_sec}s ease-in-out infinite alternate;
    }}
    @keyframes drift {{
      0% {{ transform: translate(-10%, -10%) scale(1); }}
      100% {{ transform: translate(110%, 70%) scale(1.25); }}
    }}
    .content {{
      position: relative;
      z-index: 2;
      height: 100%;
      padding: 8%;
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 24px;
    }}
    .badge {{
      display: inline-block;
      width: fit-content;
      padding: 6px 14px;
      border-radius: 999px;
      background: rgba(56,189,248,0.16);
      border: 1px solid rgba(56,189,248,0.4);
      color: #7dd3fc;
      font-size: 13px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}
    h1 {{
      font-size: clamp(24px, 4vw, 48px);
      line-height: 1.18;
      font-weight: 800;
      background: linear-gradient(90deg, #ffffff, #93c5fd);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      transition: opacity 0.5s ease, transform 0.5s ease;
    }}
    .slide-text {{
      font-size: clamp(18px, 2.5vw, 28px);
      color: #cbd5e1;
      line-height: 1.45;
      min-height: 3.2em;
      transition: opacity 0.45s ease, transform 0.45s ease;
    }}
    .progress-bar {{
      position: absolute;
      bottom: 0;
      left: 0;
      height: 6px;
      background: linear-gradient(90deg, #38bdf8, #a855f7);
      width: 0%;
      transition: width 0.1s linear;
    }}
    .controls {{
      position: absolute;
      right: 16px;
      bottom: 18px;
      z-index: 5;
      display: flex;
      gap: 8px;
    }}
    button {{
      background: rgba(15,23,42,0.8);
      color: #e2e8f0;
      border: 1px solid rgba(148,163,184,0.35);
      border-radius: 8px;
      padding: 6px 12px;
      cursor: pointer;
      font-size: 12px;
    }}
  </style>
</head>
<body>
  <div class="stage" data-duration="{duration_sec}">
    <div class="orb"></div>
    <div class="content">
      <span class="badge">Skill: {re.sub(r'[<>]', '', skill_name)}</span>
      <h1 id="headline">{safe_title}</h1>
      <p class="slide-text" id="caption"></p>
    </div>
    <div class="progress-bar" id="bar"></div>
    <div class="controls">
      <button id="toggle">Pause</button>
      <button id="restart">Replay</button>
    </div>
  </div>
  <script>
    const slides = {bullets_json};
    const totalMs = {duration_sec * 1000};
    let elapsed = 0;
    let playing = true;
    let last = performance.now();
    const caption = document.getElementById('caption');
    const bar = document.getElementById('bar');
    const toggle = document.getElementById('toggle');
    document.getElementById('restart').onclick = () => {{ elapsed = 0; playing = true; toggle.textContent = 'Pause'; }};
    toggle.onclick = () => {{ playing = !playing; toggle.textContent = playing ? 'Pause' : 'Play'; }};
    function tick(now) {{
      const dt = now - last;
      last = now;
      if (playing) {{
        elapsed = (elapsed + dt) % totalMs;
      }}
      const idx = Math.min(slides.length - 1, Math.floor((elapsed / totalMs) * slides.length));
      if (caption.textContent !== slides[idx]) {{
        caption.textContent = slides[idx];
      }}
      bar.style.width = ((elapsed / totalMs) * 100).toFixed(2) + '%';
      requestAnimationFrame(tick);
    }}
    requestAnimationFrame(tick);
  </script>
</body>
</html>
"""

    remotion_tsx = f"""import React from 'react';
import {{ AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate }} from 'remotion';

const SLIDES = {bullets_json};

export const GeneratedComposition: React.FC = () => {{
  const frame = useCurrentFrame();
  const {{ durationInFrames }} = useVideoConfig();
  const idx = Math.min(SLIDES.length - 1, Math.floor((frame / durationInFrames) * SLIDES.length));
  const opacity = interpolate(frame % Math.max(1, Math.floor(durationInFrames / SLIDES.length)), [0, 12], [0, 1], {{ extrapolateRight: 'clamp' }});

  return (
    <AbsoluteFill style={{{{ backgroundColor: '#070b14', color: '#f8fafc', padding: 64, justifyContent: 'center' }}}}>
      <h1 style={{{{ fontSize: 52, marginBottom: 24 }}}}>{safe_title}</h1>
      <p style={{{{ fontSize: 32, opacity, color: '#cbd5e1' }}}}>{{SLIDES[idx]}}</p>
    </AbsoluteFill>
  );
}};
"""
    return {"index_html": index_html, "remotion_tsx": remotion_tsx}
