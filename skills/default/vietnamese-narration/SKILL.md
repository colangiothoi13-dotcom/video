---
name: vietnamese-narration
description: Hướng dẫn đọc thuyết minh tiếng Việt tự nhiên, ngắt nghỉ đúng nhịp và kiểm soát tốc độ khớp timeline.
category: narration
mode: translate
language: vi
version: 1.0.0
---

# Skill: Thuyết Minh & Lồng Tiếng Tiếng Việt

## Mục tiêu
Đảm bảo giọng đọc AI (Gemini TTS / Edge TTS) phát âm rõ ràng, nhịp điệu tự nhiên, dễ nghe và đồng bộ tốt với hình ảnh.

## Quy tắc chuẩn bị văn bản đọc
1. **Ngắt câu bằng dấu câu chuẩn**: Dùng dấu phẩy, dấu chấm hợp lý để giọng TTS nghỉ hơi tự nhiên.
2. **Phiên âm / đọc số & ký hiệu**:
   - Chuyển ký hiệu `%`, đơn vị đo, năm tháng hoặc từ viết tắt khó đọc sang dạng đọc chuẩn tiếng Việt khi cần.
   - Tránh ký tự đặc biệt (`*`, `#`, `[]`) lọt vào chuỗi gửi cho TTS.
3. **Cân bằng âm lượng**: Giảm âm thanh gốc xuống mức nền nhẹ (ducking) khi có giọng Việt, giữ nguyên không khí của video gốc.
