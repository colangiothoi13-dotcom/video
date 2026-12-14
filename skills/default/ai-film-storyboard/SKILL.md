---
name: ai-film-storyboard
description: Hướng dẫn chuyển ý tưởng hoặc kịch bản ngắn thành kịch bản phân cảnh (storyboard) phim ngắn AI kèm visual prompt, chuyển động camera và lời thoại.
category: film
mode: ai_film
language: vi
version: 1.0.0
---

# Skill: Lên Kịch Bản & Phân Cảnh Phim Ngắn AI

## Mục tiêu
Biến một ý tưởng thô hoặc kịch bản ngắn của người dùng thành danh sách phân cảnh (scenes) hoàn chỉnh để sinh hình ảnh AI, lồng tiếng Việt và dựng phim MP4.

## Cấu trúc mỗi phân cảnh
1. **`title`**: Tên ngắn gọn của cảnh (VD: "Cảnh 1: Mở đầu bí ẩn").
2. **`visual_prompt`**: Mô tả hình ảnh chi tiết bằng tiếng Anh cho model sinh ảnh (bối cảnh, nhân vật, ánh sáng, góc máy, phong cách nghệ thuật nhất quán xuyên suốt phim, không chứa chữ viết trên ảnh).
3. **`narration_text`**: Lời thoại / lời dẫn chuyện tiếng Việt giàu cảm xúc, độ dài khớp với thời lượng cảnh.
4. **`duration_sec`**: Thời lượng hợp lý (thường 4–10 giây/cảnh).
5. **`camera_motion`**: Chuyển động máy quay nhẹ nhàng (`zoom_in`, `zoom_out`, `pan_left`, `pan_right`, `static`) để dựng hiệu ứng Ken Burns mượt mà.

## Quy tắc nhất quán
- Giữ mô tả ngoại hình nhân vật chính, bảng màu và phong cách (VD: cinematic 35mm, anime studio style, documentary...) thống nhất giữa mọi cảnh.
- Mở đầu có hook thu hút trong 3–5 giây đầu; kết thúc có điểm lắng hoặc thông điệp rõ ràng.
