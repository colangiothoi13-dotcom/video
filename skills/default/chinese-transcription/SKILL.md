---
name: chinese-transcription
description: Hướng dẫn chép lời tiếng Trung (ASR / nghe chép) kèm mốc thời gian chuẩn và đánh dấu đoạn chưa rõ.
category: transcription
mode: translate
language: zh
version: 1.0.0
---

# Skill: Chép Lời Tiếng Trung Kèm Timeline

## Mục tiêu
Trích xuất lời thoại tiếng Trung chính xác theo từng câu/đoạn với mốc thời gian (`start_sec`, `end_sec`) sạch sẽ để phục vụ dịch và lồng tiếng.

## Quy tắc thực hiện
1. **Giữ đúng mốc thời gian**: Mỗi đoạn dài lý tưởng 3–12 giây, ngắt theo ranh giới câu tự nhiên.
2. **Định danh người nói**: Nếu nhận ra có nhiều người nói, gắn nhãn `speaker` nhất quán (`Người dẫn`, `Nhân vật A`, `Nhân vật B`).
3. **Không bịa lời**: Đoạn nào chỉ có nhạc nền hoặc tiếng ồn, bỏ qua hoặc ghi chú `[nhạc nền]`. Đoạn nghe không rõ đánh dấu `[chưa rõ]`.
4. **Chuẩn hóa chữ Hán**: Giữ chữ Hán giản thể/phồn thể nhất quán theo ngữ cảnh video gốc, kèm tên riêng/thuật ngữ chuyên ngành chính xác.
