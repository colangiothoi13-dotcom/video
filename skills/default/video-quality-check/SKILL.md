---
name: video-quality-check
description: Checklist kiểm tra kỹ thuật và nội dung thành phẩm MP4, âm thanh và phụ đề trước khi xuất bản.
category: qa
mode: all
language: vi
version: 1.0.0
---

# Skill: Kiểm Tra Chất Lượng Video Thành Phẩm

## Kiểm tra kỹ thuật bắt buộc
1. **Tệp đầu ra hợp lệ**: File MP4 đọc được, không rỗng, có đủ stream video (`h264`) và audio (`aac`).
2. **Thời lượng nhất quán**: Tổng thời lượng đầu ra khớp với kế hoạch (sai lệch không vượt quá ngưỡng cho phép).
3. **Âm thanh sạch**: Không bị mất tiếng giữa chừng, không rè/clipping, tiếng gốc được giảm hợp lý khi có thuyết minh Việt.
4. **Phụ đề chuẩn**: File `.srt` có đánh số liên tục, mốc thời gian tăng dần không chồng chéo ngược, hiển thị đúng UTF-8 tiếng Việt có dấu.
