# AGENTS.md — Hướng dẫn chạy & vận hành cho `muse.ai`

Dự án **Muse AI Video Studio** là ứng dụng web local 1 cổng (`http://127.0.0.1:8000`) được đóng gói sẵn để `muse.ai` (hoặc bất kỳ coding/browser agent nào) tự chạy ngay trên máy cục bộ.

## 1. Khởi động 1 lệnh
- **Windows (PowerShell):** `.\start.ps1`
- **Linux / macOS:** `bash start.sh`
- Hoặc chạy trực tiếp: `uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000`

Kiểm tra hệ thống đã sẵn sàng:
```bash
curl http://127.0.0.1:8000/api/health
```
Kết quả mong đợi có `"status": "ok"`, `"ffmpeg_available": true`, và `"skills_count"`.

## 2. Cấu trúc Skill đã tải sẵn
Toàn bộ skill nằm trong `skills/`:
- `skills/default/`: 6 skill quy trình chuẩn (tìm nguồn, chép lời Trung, dịch Trung→Việt, thuyết minh Việt, lên kịch bản phim AI, kiểm tra chất lượng).
- `skills/external/`: các bộ skill mã nguồn mở đã tải từ GitHub:
  - `hyperframes` (`heygen-com/hyperframes`)
  - `remotion-claude-code-plugin` (`remotion-dev/claude-code-plugin`)
  - `herk-edit-kit` (`nateherkai/herk-edit-kit`)
  - `anything2explainer` (`Vincentwei1021/anything2explainer`)
  - `video-shotcraft` (`Vincentwei1021/video-shotcraft`)

Lấy danh sách skill qua API: `GET /api/skills` (hoặc `POST /api/skills/rescan` nếu vừa chép thêm skill vào `skills/`).

## 3. Luồng dùng Web UI (Browser Agent)
Mở `http://127.0.0.1:8000`:
- **Dịch video Trung → Việt**: Dán URL (Douyin, Bilibili, Xiaohongshu, YouTube...) hoặc đoạn văn bản chia sẻ vào `#translate-url-input` → bấm `#analyze-url-btn` (tùy chọn) → bấm `#translate-submit-btn`.
- **Làm phim ngắn AI / Video Code**: Bấm `#nav-studio` → nhập ý tưởng vào `#film-idea-input` → bấm `#film-render-now-btn` (Phim ngắn AI MP4) hoặc `#code-video-submit-btn` (Video Code theo skill GitHub).
- **Nhập GEMINI_API_KEY / cookies.txt**: Vào `#nav-settings` để cấu hình key hoặc dán `cookies.txt` khi nền tảng đòi đăng nhập.

## 4. Luồng gọi API trực tiếp (Khuyên dùng cho Custom Connector)
OpenAPI schema tại `http://127.0.0.1:8000/openapi.json` (Swagger UI tại `/docs`).

### Gửi tác vụ hợp nhất (`POST /api/muse/submit`)
- **Dịch video từ link bất kỳ:**
```json
{
  "mode": "translate",
  "url": "https://www.bilibili.com/video/BV1...",
  "skill_slugs": ["zh-vi-translation", "vietnamese-narration"],
  "burn_subtitles": true
}
```
- **Làm phim ngắn AI từ ý tưởng/kịch bản:**
```json
{
  "mode": "ai_film",
  "idea": "Một phi hành gia tìm thấy khu vườn bí mật trên Sao Hỏa",
  "aspect_ratio": "16:9",
  "num_scenes": 4,
  "skill_slugs": ["ai-film-storyboard", "vietnamese-narration"],
  "auto_render": true
}
```
- **Tạo video đồ họa bằng code theo skill GitHub:**
```json
{
  "mode": "code_video",
  "idea": "Giới thiệu 3 lợi ích của tự động hóa video bằng AI",
  "aspect_ratio": "16:9",
  "duration_sec": 12,
  "skill_slugs": ["ext-hyperframes"]
}
```

### Theo dõi tiến độ & lấy thành phẩm
1. Poll `GET /api/jobs/{job_id}` cho tới khi `status` là `completed` (hoặc `needs_auth` / `failed`).
2. Tải video MP4: `GET /api/media/{job_id}/output.mp4`
3. Tải phụ đề SRT: `GET /api/media/{job_id}/subtitles.srt`
4. Xem video code HTML5: `GET /api/jobs/{job_id}/code-preview`

## 5. Xử lý ngoại lệ
- **`status == "needs_auth"`**: Nguồn video (ví dụ Douyin/Bilibili bị chặn) yêu cầu cookie đăng nhập. Hãy nhắc người dùng dán nội dung `cookies.txt` qua UI Cài đặt hoặc `POST /api/settings/cookies`, rồi tạo lại tác vụ.
- **Chưa có `GEMINI_API_KEY`**: Hệ thống vẫn chạy được ở chế độ fallback (`edge-tts` tiếng Việt + storyboard/code mẫu) để kiểm thử pipeline; nhập `GEMINI_API_KEY` trong `.env` hoặc `/api/settings` để bật đầy đủ AI chép lời, dịch, sinh kịch bản và sinh ảnh.
