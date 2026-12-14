# Muse AI Video Studio

Ứng dụng web local **1 cổng duy nhất** dành cho cả người dùng và AI agent (`muse.ai`), tích hợp bộ skill dựng video từ GitHub cùng 2 luồng sản xuất hoàn chỉnh:

1. **Dịch & Thuyết minh video Trung → Việt**: Dán link (hoặc đoạn chia sẻ có chứa link) từ Bilibili, Douyin, Xiaohongshu, YouTube, TikTok... hoặc tải lên MP4 → tự phân tích metadata, tải video (`yt-dlp` + hỗ trợ `cookies.txt`), tách lời, dịch theo skill, lồng tiếng Việt (Gemini TTS hoặc `edge-tts` miễn phí) và ghép MP4 + SRT bằng FFmpeg. Cho phép sửa từng câu dịch trên web và render lại đúng đoạn đã sửa.
2. **Sáng tạo Phim AI & Video Code từ Ý tưởng / Kịch bản**:
   - **Phim ngắn AI (MP4)**: Biến ý tưởng/kịch bản thành storyboard phân cảnh có thể chỉnh sửa, sinh hình ảnh + giọng đọc Việt + hiệu ứng chuyển động Ken Burns → MP4.
   - **Video Đồ Họa bằng Code**: Sinh mã HTML5/CSS/JS (HyperFrames) & Remotion TSX bám theo các bộ skill đã tải từ GitHub (`hyperframes`, `remotion-claude-code-plugin`, `herk-edit-kit`, `anything2explainer`, `video-shotcraft`).

## Chạy nhanh trên máy local

```powershell
# Windows
.\start.ps1
```

```bash
# Linux / macOS
bash start.sh
```

Sau khi chạy, mở trình duyệt tại **http://127.0.0.1:8000** (tài liệu API tại **http://127.0.0.1:8000/docs**).

## Cấu hình tùy chọn
- Sao chép `.env.example` thành `.env` và điền `GEMINI_API_KEY` (hoặc nhập trực tiếp trong tab **Cài đặt & Muse API** trên web).
- Nếu chưa nhập `GEMINI_API_KEY`, hệ thống tự động dùng `edge-tts` tiếng Việt + fallback tạo khung hình/kịch bản mẫu để kiểm thử toàn bộ quy trình xuất MP4.
