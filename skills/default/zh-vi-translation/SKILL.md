---
name: zh-vi-translation
description: Hướng dẫn dịch tiếng Trung sang tiếng Việt tự nhiên cho thuyết minh video, giữ mạch ý, thống nhất xưng hô và cân đối thời lượng đọc.
category: translation
mode: translate
language: zh-vi
version: 1.0.0
---

# Skill: Dịch Tiếng Trung → Tiếng Việt Cho Thuyết Minh Video

## Mục tiêu
Chuyển ngữ lời thoại tiếng Trung sang tiếng Việt tự nhiên, dễ nghe, sát nghĩa gốc và khớp với nhịp thời lượng của từng đoạn video.

## Nguyên tắc dịch
1. **Tự nhiên như văn nói**: Tránh dịch word-by-word kiểu Hán-Việt cứng nhắc. Ưu tiên câu tiếng Việt gãy gọn, mạch lạc khi đọc thành tiếng.
2. **Thống nhất thuật ngữ & xưng hô**:
   - Lập bảng tên riêng, địa danh, thuật ngữ xuyên suốt video.
   - Giữ nhất quán đại từ xưng hô (tôi/mình, các bạn, anh/chị...) theo phong cách kênh.
3. **Cân đối độ dài đọc (Lip/Time-fit)**:
   - Độ dài bản dịch tiếng Việt phải phù hợp để đọc vừa khoảng thời gian `end_sec - start_sec` ở tốc độ tự nhiên (~14–18 ký tự/giây hoặc ~3–4 tiếng/giây).
   - Nếu câu gốc quá dày thông tin, cô đọng lại cách diễn đạt nhưng tuyệt đối không bỏ sót ý chính.
4. **Không thêm chú thích thừa vào lời đọc**: Lời dịch xuất ra chỉ chứa câu thoại sẽ đọc, không chèn ngoặc giải thích dài dòng.
