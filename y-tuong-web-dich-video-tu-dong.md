# Đề xuất sản phẩm: Web tự tìm, dịch và thuyết minh video tiếng Việt

**Phiên bản:** 1.0 — ngày 04/12/2026.  
**Trạng thái:** Tài liệu ý tưởng, thiết kế nghiệp vụ và điều kiện kiểm chứng. Chưa triển khai ứng dụng.  
**Người sử dụng ban đầu:** Một chủ tài khoản, sử dụng tài khoản Muse hiện có và Gemini API riêng.  
**Mục tiêu:** Mỗi ngày tạo 1 video dài 30–60 phút và 2–3 video ngắn; tự thực hiện từ tìm nguồn hoặc nhận link đến xuất video có tiếng Việt.

> Cách đọc tài liệu: “Yêu cầu đã có” là mong muốn người dùng đã nêu. “Đề xuất” là lựa chọn thiết kế để có một phương án cụ thể, có thể sửa trước khi lập trình. “Cần kiểm chứng” là khả năng chưa được chứng minh trên tài khoản, nguồn video hoặc dịch vụ thực tế.

## Mục lục

1. [Ý tưởng và phạm vi](#1-ý-tưởng-và-phạm-vi)
2. [Những điều phải hiểu đúng trước khi xây](#2-những-điều-phải-hiểu-đúng-trước-khi-xây)
3. [Vai trò của từng thành phần](#3-vai-trò-của-từng-thành-phần)
4. [Skill được lưu ở đâu và AI dùng thế nào](#4-skill-được-lưu-ở-đâu-và-ai-dùng-thế-nào)
5. [Đưa link video vào hệ thống](#5-đưa-link-video-vào-hệ-thống)
6. [Luồng tự động hằng ngày](#6-luồng-tự-động-hằng-ngày)
7. [Cách Muse hoạt động](#7-cách-muse-hoạt-động)
8. [Cách Gemini hoạt động](#8-cách-gemini-hoạt-động)
9. [Màn hình, nút bấm và hành vi](#9-màn-hình-nút-bấm-và-hành-vi)
10. [Tài khoản, đăng nhập và yêu cầu cho phép](#10-tài-khoản-đăng-nhập-và-yêu-cầu-cho-phép)
11. [Nơi lưu video và chính sách lưu trữ](#11-nơi-lưu-video-và-chính-sách-lưu-trữ)
12. [Trạng thái và xử lý sự cố](#12-trạng-thái-và-xử-lý-sự-cố)
13. [Quy tắc nghiệp vụ](#13-quy-tắc-nghiệp-vụ)
14. [Dữ liệu và hợp đồng kết nối dự kiến](#14-dữ-liệu-và-hợp-đồng-kết-nối-dự-kiến)
15. [Chi phí và kiểm soát ngân sách](#15-chi-phí-và-kiểm-soát-ngân-sách)
16. [Kiến trúc và phương án triển khai](#16-kiến-trúc-và-phương-án-triển-khai)
17. [Thứ tự thực hiện và tiêu chí nghiệm thu](#17-thứ-tự-thực-hiện-và-tiêu-chí-nghiệm-thu)
18. [Ví dụ một ngày sử dụng](#18-ví-dụ-một-ngày-sử-dụng)
19. [Những lựa chọn còn mở](#19-những-lựa-chọn-còn-mở)
20. [Nguồn tham khảo](#20-nguồn-tham-khảo)

## 1. Ý tưởng và phạm vi

### 1.1. Trải nghiệm mong muốn

Người dùng cấu hình chủ đề, tài khoản, giọng đọc, lịch và ngân sách một lần. Sau đó hệ thống tìm video hoặc dùng danh sách link đã nhập, chọn nguồn phù hợp, lấy lời thoại, dịch sang tiếng Việt, tạo giọng, ghép video và lưu thành phẩm. Người dùng mở web để xem kết quả, chỉnh sửa khi muốn hoặc xử lý những yêu cầu cần đăng nhập và cho phép.

Hai cách đưa việc vào hệ thống đều được hỗ trợ:

- **Tự tìm:** Muse tìm video theo tiêu chí định sẵn rồi gửi danh sách ứng viên về web.
- **Có link sẵn:** Người dùng dán một hay nhiều link; hệ thống tự phân tích và tiếp tục quy trình. Cách này có thể vận hành ngay cả khi kết nối tìm kiếm của Muse đang bị gián đoạn.

### 1.2. Yêu cầu đã có

- Video gốc chủ yếu là tiếng Trung; người dùng linh hoạt về nền tảng.
- Hỗ trợ video dài 30–60 phút và video ngắn.
- Sản lượng mục tiêu: 1 video dài và 2–3 video ngắn mỗi ngày.
- Dùng tài khoản Muse hiện có để hỗ trợ tìm kiếm, tự động hóa; dùng Gemini API để xử lý nội dung và tạo tiếng Việt.
- Có cơ chế gắn, quản lý và sử dụng skill.
- Luồng thông thường tự chạy đến khi xuất video, không cần gọi AI hay bấm duyệt từng video.
- Chấp nhận kết nối tài khoản cá nhân để dùng các dịch vụ cần thiết; khi cần đăng nhập hoặc cấp quyền thì phải hỏi người dùng.
- Giai đoạn hiện tại chỉ viết tài liệu, chưa viết code, tạo lịch thật hay kết nối tài khoản thật.

### 1.3. Đề xuất mặc định để cụ thể hóa bản đầu

| Hạng mục | Mặc định đề xuất | Có thể thay đổi |
|---|---|---|
| Số video ngắn | 3/ngày, cho phép đổi thành 2 | Có |
| Độ dài video ngắn | 1–3 phút | Có |
| Nguồn video ngắn | Tìm từng video độc lập | Có thể bổ sung cắt từ video dài |
| Giọng | Một giọng thuyết minh Việt cố định trong một video | Có |
| Âm thanh gốc | Giảm tiếng gốc khi có lời Việt | Có |
| Phụ đề | Xuất SRT; bật/tắt đốt phụ đề lên hình | Có |
| Chất lượng xuất | Giữ tỉ lệ khung hình, tối đa 1080p, không nâng giả độ phân giải | Có |
| Chế độ duyệt | Tự động hoàn thành, hỏi khi gặp đăng nhập, quyền hoặc ngoại lệ | Có |
| Múi giờ | Asia/Bangkok, UTC+7 | Có |

Các giá trị trên là đề xuất của người thiết kế, chưa phải lựa chọn người dùng đã xác nhận từng mục.

### 1.4. Đầu ra của một công việc

- Video MP4 có lời Việt, có thể phát và tải từ thư viện riêng.
- Phụ đề Việt SRT; có thể thêm bản song ngữ.
- Bản lời gốc và bản dịch có mốc thời gian.
- File tiếng Việt riêng nếu người dùng muốn tải.
- Link nguồn gốc, thông tin nguồn, phiên bản skill, cấu hình giọng và lịch sử xử lý.
- Chi phí đã ghi nhận hoặc ước tính có ghi rõ mức chắc chắn.

### 1.5. Phạm vi mở rộng sau bản đầu

Lồng nhiều nhân vật, khớp khẩu hình, tách sạch lời gốc khỏi nhạc, dịch chữ trong hình, xử lý phụ đề Trung đã nằm trên hình, tự cắt highlight và tự đăng lên mạng xã hội là các tính năng riêng. Chúng chỉ được tính vào phạm vi khi có yêu cầu và thiết kế bổ sung. Bản đầu giữ nguyên hình gốc và tập trung vào lời thoại, tiếng Việt, phụ đề và xuất file.

## 2. Những điều phải hiểu đúng trước khi xây

### 2.1. Có link không đồng nghĩa AI đã xem được video

Người dùng chỉ cần nhập link ở giao diện. Bên trong hệ thống vẫn cần xác định link dẫn đến trang xem, tệp video, kênh hay bộ sưu tập; lấy metadata; rồi lấy được tệp, phụ đề hoặc âm thanh mà dịch vụ AI thực sự truy cập được.

Gemini có các phương thức nhận video, trong đó tài liệu mô tả URL YouTube công khai. Điều này không bảo đảm mọi link Douyin, Bilibili hoặc trang đăng nhập đều có thể gửi nguyên URL cho Gemini rồi nhận bản dịch đầy đủ. Với nguồn khác, backend cần đường lấy nội dung phù hợp và kiểm chứng riêng. [Tài liệu đầu vào video của Gemini](https://ai.google.dev/gemini-api/docs/video-understanding)

### 2.2. Muse, Gemini và bộ xử lý video là ba vai trò

Muse đề xuất nguồn và thực hiện thao tác tìm kiếm thông qua khả năng của tài khoản. Gemini xử lý ngôn ngữ và tạo tiếng. Backend quản lý file, trạng thái, lịch công việc, quyền, ngân sách và ghép video. Một phản hồi “đã xong” từ AI không được coi là thành phẩm nếu chưa có file và kết quả kiểm tra tương ứng.

### 2.3. Lịch Muse kết hợp connector còn cần thử thực tế

Meta xác nhận có tác vụ lặp theo lịch và có Custom Connector. Tài liệu công khai chưa bảo đảm rằng trên tài khoản cụ thể, một tác vụ tìm video rồi ghi dữ liệu sang connector sẽ luôn chạy mà không chờ duyệt. [Lịch Muse](https://www.meta.com/en-gb/help/superintelligence/1484325780075655/), [Custom Connector](https://www.meta.com/en-gb/help/superintelligence/1687253048996149/)

Bởi vậy, trong tài liệu này, vai trò Muse trong tìm kiếm hằng ngày là **phương án tích hợp ưu tiên, có điều kiện kiểm chứng**. Không ghi trạng thái “tự động hoàn toàn đã sẵn sàng” trước khi vượt bài thử ở mục 17.

### 2.4. Tự động hóa có các điểm dừng chủ động

Quy trình thông thường tự chạy. Khi gặp tài khoản chưa kết nối, phiên hết hạn, quyền chưa có, CAPTCHA, phát sinh mua dịch vụ hoặc nội dung không lấy được thì chuyển sang trạng thái tương ứng. Hệ thống hỏi đúng người dùng, lưu tiến độ và tiếp tục từ bước phù hợp sau khi đã giải quyết. Việc này đáp ứng mong muốn người dùng được hỏi khi cần đăng nhập và cho phép.

## 3. Vai trò của từng thành phần

| Thành phần | Nhận gì | Làm gì | Trả ra gì | Ranh giới |
|---|---|---|---|---|
| Người dùng | Kết quả, câu hỏi cần xử lý | Chọn cấu hình, kết nối tài khoản, cấp quyền | Quyết định, cấu hình, nguồn có sẵn | Không cần thao tác từng video trong luồng bình thường |
| Muse | Chủ đề, quy tắc tìm kiếm, lịch đã thiết lập | Tìm nguồn, đọc thông tin công khai/được cấp quyền, gửi ứng viên | Link, tiêu đề, tác giả, thời lượng nếu có, lý do chọn | Không được coi là đã lấy file chỉ vì tìm thấy link |
| Gemini xử lý nội dung | Lời gốc, đoạn âm thanh/video khi cần, hướng dẫn dịch | Chép lời, phân tích ngữ cảnh, dịch và kiểm tra ngôn ngữ | Lời gốc, bản dịch, bảng thuật ngữ, cảnh báo | Tách các yêu cầu theo model và loại đầu vào được hỗ trợ |
| Gemini TTS | Văn bản Việt đã chốt và chỉ dẫn giọng phù hợp | Sinh âm thanh cho từng đoạn | File âm thanh và metadata thực có | Không tự tải video hoặc ghép MP4 |
| Backend điều phối | Yêu cầu, ứng viên, cấu hình, sự kiện | Chọn nguồn, giữ trạng thái, gọi dịch vụ, kiểm soát ngân sách | Công việc và kết quả có thể theo dõi | Là nơi kiểm tra điều kiện trước hành động |
| Bộ xử lý media | Video, audio, phụ đề, timeline | Tách tiếng, căn đoạn, trộn âm, render, kiểm tra file | MP4, audio, SRT, báo cáo kiểm tra | Chạy bằng công cụ xử lý media, không dựa vào lời hứa của AI |
| Kho lưu trữ | File và dữ liệu nghiệp vụ | Lưu riêng tư, cấp link xem/tải, quản lý thời hạn | Tệp có quyền truy cập | Không dùng thư mục mã nguồn để chứa video sản xuất |

Muse và Gemini không cần tự trò chuyện trực tiếp. Chúng phối hợp thông qua công việc, dữ liệu và kết quả mà backend lưu lại.

## 4. Skill được lưu ở đâu và AI dùng thế nào

### 4.1. Quyết định về nơi lưu

**Bản mẫu trong folder dự án; bản đang có hiệu lực trong kho skill của backend.**

| Nơi | Vai trò | Ai sửa | AI nhận bằng cách nào |
|---|---|---|---|
| `skills/` trong mã nguồn dự kiến | Các mẫu mặc định, hướng dẫn cấu trúc, tài liệu tham khảo | Người phát triển | Dùng để khởi tạo, nâng cấp có kiểm soát và khôi phục |
| Cơ sở dữ liệu của backend | Bản đã xuất bản, phiên bản, trạng thái kích hoạt | Chủ web qua màn hình Skill | Backend đọc bản đã xuất bản cho công việc |
| Kho file riêng của backend | Từ điển, ví dụ dịch, tài liệu kèm skill | Chủ web qua màn hình Skill | Backend lấy tài liệu được phép để tạo ngữ cảnh |
| Bộ nhớ công việc | Bản chụp skill của một công việc | Hệ thống tạo, không sửa trực tiếp | Giữ nhất quán khi xử lý nhiều đoạn |
| Muse | Hướng dẫn cách dùng connector và nhận tiêu chí tìm kiếm | Thiết lập ban đầu theo cơ chế thực tế hỗ trợ | Lấy tiêu chí qua connector hoặc gói hướng dẫn đã kiểm chứng |

Các đường dẫn trong phần này là cấu trúc dự kiến của sản phẩm tương lai; chưa được tạo trong workspace hiện tại.

**Quy tắc nguồn có hiệu lực:** Backend chỉ chạy phiên bản đã xuất bản trong cơ sở dữ liệu. Sửa file mẫu trong dự án không âm thầm thay skill đang chạy. Phải nhập thành bản nháp, kiểm tra, rồi xuất bản. Khôi phục cũng tạo phiên bản mới để giữ lịch sử.

### 4.2. Ví dụ cấu trúc thư mục mẫu

- `skills/video-discovery/SKILL.md`: tiêu chí tìm kiếm và đánh giá nguồn.
- `skills/chinese-transcription/SKILL.md`: nhận diện lời Trung và cách đánh dấu chỗ chưa rõ.
- `skills/zh-vi-translation/SKILL.md`: cách dịch, tên riêng, xưng hô và thời lượng câu.
- `skills/vietnamese-narration/SKILL.md`: giọng, cách phát âm và nhịp đọc.
- `skills/video-quality-check/SKILL.md`: yêu cầu kiểm tra thành phẩm.
- `skills/references/`: các tài liệu mẫu không chứa thông tin đăng nhập.

Đây là cách đóng gói hướng dẫn của ứng dụng. Không mặc định rằng Muse có sẵn cơ chế cài đúng cấu trúc thư mục này. Meta mô tả skills của Muse là các khả năng tích hợp sẵn; cách bổ sung hướng dẫn riêng phải phù hợp cơ chế đã thử trên tài khoản. [Tài liệu skills Muse](https://www.meta.com/en-gb/help/superintelligence/2797651547267109/)

### 4.3. Thông tin của một skill

Tên, mô tả, mục đích, bước áp dụng, ngôn ngữ, phiên bản, trạng thái nháp/xuất bản/ngừng dùng, hướng dẫn, tài liệu tham khảo, định dạng đầu ra, model tương thích nếu có, người sửa, thời gian sửa và kết quả thử gần nhất.

Skill chứa quy trình chuyên môn. Các giá trị như giờ chạy, số video/ngày, khóa API, hạn mức tiền và quyền truy cập tài khoản thuộc các phần cấu hình khác, không nhét vào nội dung skill.

### 4.4. Cách nạp skill khi chạy

1. Khi công việc bắt đầu, backend chụp lại các phiên bản skill, cấu hình giọng và model.
2. Bước tìm kiếm cung cấp cho Muse tiêu chí từ bản chụp.
3. Bước dịch tạo yêu cầu Gemini từ skill dịch, bảng thuật ngữ toàn video và nội dung đoạn.
4. Bước tạo tiếng chuyển skill đọc thành văn bản/chỉ dẫn hoặc tham số mà model TTS được chọn hỗ trợ. Không giả định model TTS có cùng tham số hệ thống với model dịch.
5. Các công cụ cần thiết được backend cung cấp riêng. Một file hướng dẫn không tự cấp khả năng tải video, chạy lệnh hoặc truy cập tài khoản.
6. Kết quả kiểm tra được ghi cùng phiên bản skill để biết thay đổi nào ảnh hưởng chất lượng.

### 4.5. Sửa skill khi đang xử lý video

Công việc đang chạy tiếp tục dùng bản chụp cũ. Video mới dùng bản vừa xuất bản. Muốn áp dụng bản mới cho video cũ, người dùng chọn “Tạo phiên bản mới với skill hiện tại”; hệ thống hiện phần sẽ chạy lại và chi phí dự kiến trước khi thực hiện.

### 4.6. Quyền của skill

Bản đầu cho phép nhập hướng dẫn dạng văn bản và tài liệu. Tệp mã thực thi trong một gói skill không tự được chạy. Khả năng thực thi mã bổ sung phải được thiết kế và cấp quyền riêng. Nội dung trong video, mô tả nguồn hoặc trang web được coi là dữ liệu đầu vào, không được tự sửa quy tắc, xin thêm quyền hoặc thay ngân sách.

## 5. Đưa link video vào hệ thống

### 5.1. Trải nghiệm dán link

Màn hình “Thêm video” có ô dán văn bản nhiều dòng. Người dùng có thể dán URL hoặc đoạn chia sẻ có chứa URL. Web trích xuất link, hiển thị danh sách để tránh nhận nhầm các link phụ, rồi chạy kiểm tra nguồn.

Người dùng không phải tự tải video về máy trong luồng bình thường. Nếu nguồn không hỗ trợ lấy file, hệ thống giải thích đúng nguyên nhân và cho phép đổi link, chọn ứng viên khác hoặc tải tệp gốc lên.

### 5.2. Quy trình xử lý một link

| Bước | Việc thực hiện | Hiển thị với người dùng |
|---|---|---|
| Nhận link | Trích URL, loại ký tự thừa, nhận biết link rút gọn | “Đang nhận diện nguồn” |
| Chuẩn hóa | Theo chuyển hướng hợp lệ, lấy mã video/tập nếu có | Nền tảng và link chuẩn |
| Phân loại | Video đơn, kênh, danh sách phát, trang khác | Loại nguồn; yêu cầu chọn phạm vi khi cần |
| Lấy thông tin | Tiêu đề, ảnh, thời lượng, ngôn ngữ dự kiến | Thẻ xem trước, đánh dấu trường chưa xác minh |
| Kiểm tra trùng | So mã nguồn; sau khi tải có thêm dấu vân tay tệp | “Đã xử lý”, “Đang có tác vụ” hoặc “Nguồn mới” |
| Kiểm tra truy cập | Xem có cần phiên đăng nhập hay quyền bổ sung | Tự tiếp tục hoặc “Cần bạn đăng nhập” |
| Lấy nội dung | Tải tệp/subtitle/audio qua phương thức hỗ trợ | Tiến độ thật nếu đo được |
| Kiểm tra file | Đọc được, đủ thời lượng, có track âm thanh phù hợp | Sẵn sàng xử lý hoặc lỗi có lý do |

### 5.3. “AI tự hiểu” có nghĩa cụ thể

Hệ thống tự điền thông tin, đề xuất ngôn ngữ, phân loại dài/ngắn, lấy lời, dịch và tạo tiếng theo cấu hình đã lưu. Trường hợp chưa có đủ dữ liệu thì hiển thị “chưa xác minh”, không tự đoán tiêu đề, thời lượng hoặc nội dung như thể đã xem được file.

Nếu link là kênh hoặc danh sách phát, không tải tất cả một cách ngầm định. Với nguồn đã cấu hình từ trước, dùng quy tắc số lượng và thời gian; với nguồn mới, hỏi phạm vi một lần rồi có thể lưu thành quy tắc.

### 5.4. Nguồn nào được hỗ trợ

Trước phát hành phải có bảng nền tảng đã thử, gồm: tìm kiếm, đọc metadata, lấy phụ đề, lấy file, tài khoản cần thiết và lỗi thường gặp. Giao diện chỉ gắn nhãn “hỗ trợ” cho khả năng đã thử. “Có thể mở trang” và “có thể tải file để render” là hai trạng thái riêng.

Video không có quyền truy cập, bị giới hạn hoặc không lấy được file thì chuyển sang yêu cầu xử lý hoặc nguồn thay thế. Hệ thống không coi việc người dùng có tài khoản là mặc nhiên có quyền tải và sử dụng mọi nội dung.

### 5.5. Phạm vi đọc URL

Backend chỉ nhận các loại URL và đích tải đã hỗ trợ, kiểm tra cả sau chuyển hướng; không để một link nguồn khiến máy chủ đọc địa chỉ nội bộ, trang quản trị hoặc dữ liệu không liên quan. URL có token đăng nhập phải được che trong nhật ký và không gửi sang AI nếu không cần thiết.

## 6. Luồng tự động hằng ngày

### 6.1. Chuẩn bị kế hoạch ngày

Đề xuất ví dụ: 07:00 theo Asia/Bangkok. Hệ thống có một kế hoạch ngày gồm 1 vị trí video dài và 3 vị trí video ngắn. Khi người dùng chọn 2 video ngắn, chỉ tạo 2 vị trí ngắn. Ngày được tính theo múi giờ cấu hình, không theo múi giờ mặc định của máy chủ.

Kế hoạch là bản ghi nghiệp vụ duy nhất. Một lần kích hoạt lặp, gửi lại connector hoặc khởi động lại máy chủ không tự tạo thêm chỉ tiêu cùng ngày.

### 6.2. Luồng có Muse tìm kiếm

1. Backend chuẩn bị kế hoạch ngày và ngân sách còn lại.
2. Tác vụ đã hẹn trong Muse thức dậy theo cơ chế được kiểm chứng.
3. Muse đọc tiêu chí tìm kiếm và các vị trí chưa đủ nguồn qua connector.
4. Muse tìm số ứng viên hữu hạn, đề xuất tối đa 3 nguồn cho mỗi vị trí còn thiếu.
5. Muse gửi danh sách ứng viên về backend. Việc gửi dữ liệu chưa đồng nghĩa đã tạo thành phẩm.
6. Backend kiểm tra tính hợp lệ, chống trùng và chọn một nguồn cho từng vị trí.
7. Backend lấy file rồi gọi lần lượt bước chép lời, dịch, tạo tiếng và render.
8. Các video ngắn có thể hoàn thành trước video dài; mỗi vị trí có trạng thái riêng.
9. Kiểm tra đạt thì đưa vào thư viện, đánh dấu đủ chỉ tiêu tương ứng và gửi thông báo.

### 6.3. Luồng ưu tiên link có sẵn

Người dùng có thể đưa link vào hàng chờ trước ngày chạy. Đề xuất mặc định ưu tiên nguồn đã nhập và hợp lệ, sau đó Muse chỉ tìm bù phần thiếu. Người dùng có thể chọn để link chạy ngay như tác vụ thủ công; tác vụ thủ công mặc định không làm thay đổi chỉ tiêu ngày, trừ khi gán rõ vào một vị trí.

### 6.4. Quy tắc giữa lịch web và lịch Muse

- Web giữ cấu hình kế hoạch, chỉ tiêu, trạng thái và quyền nhận công việc.
- Lịch Muse là cơ chế đánh thức phần tìm kiếm, không phải nguồn quyết định một video đã hoàn thành.
- Bản đầu không giả định web có API để tự tạo, sửa hoặc xóa lịch bên Muse.
- Khi người dùng sửa lịch trên web, hiển thị “Cần đồng bộ với Muse” và hướng dẫn thay đổi lịch tại Muse nếu chưa có phương thức đã kiểm chứng.
- Tạm dừng trên web chặn nhận nguồn mới và tạo bước mới, kể cả Muse vẫn gửi; web báo rõ lịch Muse có thể vẫn đang tồn tại.
- Hủy lịch phía web không được hiển thị như đã xóa lịch Muse nếu chưa có bằng chứng xác nhận.
- Sự kiện Muse gửi được gắn kế hoạch/ngày/vị trí và mã chống gửi trùng.

### 6.5. Khi phần tìm kiếm Muse bị dừng

Ghi “Đang chờ Muse” hoặc “Cần duyệt tại Muse” khi có bằng chứng. Nếu chỉ quá hạn mà chưa biết nguyên nhân thì ghi “Chưa nhận được nguồn”, không tự khẳng định đang chờ duyệt. Công việc đã có link tiếp tục chạy. Hệ thống không lặp gọi vô hạn hoặc tự thay Muse bằng một dịch vụ có phí khác.

## 7. Cách Muse hoạt động

### 7.1. Thiết lập ban đầu

Người dùng đăng nhập Muse trong giao diện của Muse, kết nối dịch vụ web qua phương thức Custom Connector thực tế hỗ trợ và chấp thuận đúng phạm vi. Người phát triển cung cấp địa chỉ dịch vụ HTTPS, mô tả API và hướng dẫn sử dụng. Đây là thiết lập một lần, có thể phải làm lại khi quyền hoặc phiên hết hạn.

Phương án REST/API mô tả bằng OpenAPI và phương án MCP cần được thử để chọn. Không coi MCP là điều kiện bắt buộc đã được Meta bảo đảm cho mọi tài khoản.

### 7.2. Nhiệm vụ trong một lần tìm kiếm

- Lấy chủ đề, ngôn ngữ, khoảng thời lượng, nguồn ưu tiên, danh sách loại trừ và số vị trí còn thiếu.
- Chuyển chủ đề thành từ khóa tiếng Trung khi hữu ích.
- Tìm nguồn qua trình duyệt/công cụ mà Muse thực sự có quyền dùng.
- Mở và đối chiếu thông tin ứng viên khi có thể.
- Trả URL gốc, URL chuẩn nếu có, tiêu đề, tác giả, thời lượng, lý do phù hợp, thời điểm tìm và mức chắc chắn của thông tin.
- Đánh dấu nếu đã gặp đăng nhập, vùng hạn chế hoặc chưa xác minh thời lượng.
- Gửi ứng viên bằng công cụ connector, chờ mã xác nhận từ backend.
- Kết thúc phần tìm kiếm khi đã đủ ứng viên hoặc chạm giới hạn tìm kiếm của lượt đó.

### 7.3. Những việc không giao Muse làm mặc định

Không giao Muse giữ khóa Gemini, lưu toàn bộ video dài trong chat, tự quyết tăng ngân sách hoặc tự xác nhận video cuối đã đạt. Việc tách tiếng, lưu file dài và render thuộc backend. Phạm vi này giúp giảm phụ thuộc vào trạng thái cuộc trò chuyện và tài nguyên bên trong tài khoản Muse.

### 7.4. Khi Muse gặp đăng nhập hoặc quyền

Muse có thể hiện yêu cầu trực tiếp trong ứng dụng của nó. Web chỉ hiển thị lại yêu cầu cụ thể nếu connector hoặc cơ chế tích hợp thực sự chuyển được thông tin. Nếu chưa có kênh đó, web chỉ nhắc người dùng kiểm tra Muse; không tạo nút “Cho phép” giả như có thể giải quyết thay yêu cầu bên Muse.

Sau khi người dùng đăng nhập/duyệt ở nơi yêu cầu, Muse tiếp tục hoặc chạy lại phần tìm kiếm theo khả năng đã thử. Backend giữ mã kế hoạch để nhận kết quả trễ mà không tạo công việc trùng.

### 7.5. Kiểm tra kết nối

Nút “Kiểm tra Muse” xác nhận các mức riêng: backend đang sẵn sàng, đã nhận cuộc gọi hợp lệ từ Muse, đã nhận ứng viên, đã vượt bài thử theo lịch. Không hiển thị “đã kết nối Muse thành công” chỉ vì API của chính web trả HTTP thành công.

## 8. Cách Gemini hoạt động

### 8.1. Kết nối API

Người dùng thêm khóa Gemini qua trường bí mật ở trang Tài khoản, hoặc nhập ở công cụ quản lý bí mật dành cho chủ máy chủ. Khóa được giữ phía backend; trình duyệt không gọi API bằng khóa được nhúng vào mã giao diện. Một phép thử nhỏ được dùng để kiểm tra khóa và model; giao diện báo trước nếu phép thử có thể tính phí.

Gemini API là dịch vụ được backend gọi theo tiến độ công việc. Tính năng đặt lịch trong ứng dụng Gemini không phải thành phần bắt buộc của phương án này.

### 8.2. Lấy lời gốc

1. Backend ưu tiên phụ đề nguồn có mốc thời gian và đúng nội dung.
2. Kiểm tra sơ bộ xem phụ đề có bỏ đoạn, sai ngôn ngữ hoặc lệch đáng kể không.
3. Nếu cần chép lời, tách âm thanh và chia đoạn có khoảng chồng nhỏ để tránh mất từ ở ranh giới.
4. Yêu cầu Gemini trả lời gốc, ngôn ngữ, vị trí thời gian và chỗ chưa nghe rõ; backend đối chiếu kết quả giữa các đoạn.
5. Mốc thời gian do mô hình trả không được mặc nhiên coi là chính xác từng từ. Cần thử độ lệch; nếu không đạt, bổ sung công cụ căn chỉnh thời gian hoặc ASR chuyên dụng theo phương án được thống nhất.
6. Nếu không có tiếng nói, nhiều nhạc hoặc ngôn ngữ ngoài cấu hình, ghi trạng thái tương ứng thay vì bịa lời.

### 8.3. Chuẩn bị ngữ cảnh toàn video

Từ lời gốc, tạo bảng tên riêng, thuật ngữ, vai trò người nói nếu nhận diện được, đại từ xưng hô, giọng văn và tóm tắt bối cảnh. Mọi đoạn dịch được cung cấp phần ngữ cảnh cần thiết; không liên tục gửi toàn bộ video và toàn bộ lịch sử vào mọi yêu cầu.

### 8.4. Dịch sang tiếng Việt

- Giữ ý và thông tin quan trọng; văn phong theo skill được chọn.
- Thống nhất tên, thuật ngữ và xưng hô.
- Giữ liên kết giữa câu gốc, câu dịch và mốc thời gian.
- Đề xuất câu ngắn hơn nếu thời lượng đọc khó vừa khung, không tự bỏ nội dung quan trọng.
- Khi câu không chắc nghĩa, ghi cờ cần kiểm tra; quy tắc tự động quyết định thử lại hay chuyển ngoại lệ.
- Các nội dung cần thấy hình mới hiểu được có thể dùng thêm ảnh khung hình hoặc đoạn video cần thiết. Giao diện ghi nhận loại dữ liệu đã gửi và chi phí liên quan.

### 8.5. Tạo giọng Việt

Gemini TTS có khả năng sinh tiếng từ văn bản; phải chọn model và hình thức điều khiển giọng đang được hỗ trợ khi triển khai. [Tài liệu TTS](https://ai.google.dev/gemini-api/docs/speech-generation)

Backend thực hiện:

1. Chia bản dịch thành các đoạn đọc phù hợp với giới hạn model, dấu câu và timeline.
2. Dùng cùng một giọng/cấu hình trong video; lưu cấu hình thực tế cho từng đoạn.
3. Tạo file cho từng đoạn, đo thời lượng và kiểm tra file có dữ liệu âm thanh.
4. Căn đầu đoạn theo lời gốc; giữ khoảng nghỉ hợp lý.
5. Nếu lời Việt quá dài, thử chỉnh nhịp trong giới hạn hoặc viết gọn lại câu rồi tạo lại.
6. Đề xuất giới hạn biến đổi tốc độ 0,9–1,1 lần cho bản đầu; vượt giới hạn thì xử lý lại câu hoặc đưa ngoại lệ. Giá trị này cần nghe thử trước khi chốt.
7. Tạo lại riêng đoạn thiếu/lỗi; không mặc định tạo lại toàn bộ video.

Giữ giọng ổn định giữa nhiều yêu cầu là tiêu chí cần thử, không phải bảo đảm chỉ bằng tên giọng. Nội dung dài phải có nghe thử các đoạn đầu, giữa, cuối trong giai đoạn nghiệm thu.

### 8.6. Ghép và kiểm tra

Backend tạo timeline, trộn tiếng và render bằng công cụ media. Đề xuất bản đầu giảm âm lượng tiếng gốc khi có lời Việt. Tách riêng lời gốc để giữ nhạc là lựa chọn có bước xử lý và chi phí riêng; không hứa tách sạch trên mọi video.

Kiểm tra máy gồm: file đọc được; có hình và tiếng; các đoạn dự kiến đều có kết quả; timeline không vượt biên; phụ đề hợp lệ; thời lượng đầu ra so với đầu vào nằm trong ngưỡng cấu hình. Đề xuất sai lệch tổng tối đa 1 giây cho bản giữ nguyên timeline. Chất lượng dịch và giọng còn có phần đánh giá AI/nghe thử, không thay thế được bằng việc file render thành công.

### 8.7. Khi sửa kết quả

Sửa câu dịch làm các file âm thanh phụ thuộc câu đó trở thành “cần cập nhật”. Tạo lại giọng chỉ ở đoạn chịu ảnh hưởng, rồi xuất một phiên bản video mới. Bản cũ vẫn xem được cho đến khi người dùng xóa theo chính sách lưu trữ.

## 9. Màn hình, nút bấm và hành vi

### 9.1. Thanh điều hướng

Tổng quan · Thêm video · Tìm nguồn · Hàng đợi · Thư viện · Skill · Lịch tự động · Tài khoản & quyền · Chi phí · Cài đặt.

### 9.2. Tổng quan

Hiển thị chỉ tiêu hôm nay, số đã xong dài/ngắn, công việc đang chạy, lỗi cần xử lý, ngân sách còn lại, dung lượng, trạng thái Muse/Gemini và lần nhận dữ liệu gần nhất.

| Nút | Hành vi |
|---|---|
| **Thêm link video** | Mở trang nhập link |
| **Bật tự động** | Kiểm tra cấu hình, ngân sách và trạng thái kiểm chứng; không giấu điều kiện chưa đạt |
| **Tạm dừng tự động** | Dừng lên lịch bước mới; lời gọi ngoài đang gửi có thể phải chờ kết thúc |
| **Tiếp tục** | Cho phép xử lý lại những bước đủ điều kiện |
| **Xem việc cần bạn xử lý** | Lọc yêu cầu đăng nhập, quyền, ngân sách hoặc lựa chọn chưa rõ |
| **Xem thành phẩm hôm nay** | Mở thư viện với bộ lọc ngày |

### 9.3. Thêm video

Trường nhập: văn bản chứa link, loại dài/ngắn/tự nhận diện, chủ đề, bộ skill, giọng, chế độ phụ đề, ưu tiên chạy ngay hay đưa vào kế hoạch ngày.

| Nút | Hành vi và điều kiện |
|---|---|
| **Phân tích link** | Đọc metadata; không tự bắt đầu render tính phí |
| **Xem nguồn** | Mở trang gốc |
| **Áp dụng cấu hình mặc định** | Điền bộ skill, giọng, đầu ra đã lưu |
| **Xem dự toán** | Hiện khoảng chi phí và phần chưa biết |
| **Đưa vào hàng đợi** | Tạo công việc sau kiểm tra; xử lý tự động nếu đã có quyền và ngân sách |
| **Đưa vào lịch** | Gán link vào một vị trí của ngày chọn |
| **Tải tệp lên** | Cách thay thế khi người dùng có file và link không lấy được |

Nếu đã bật quyền tự chạy theo cấu hình, chỉ cần đưa vào hàng đợi; không hỏi duyệt lại từng bước thông thường. Việc thay đổi đáng kể phạm vi, ngân sách hoặc tài khoản sẽ tạo yêu cầu riêng.

### 9.4. Tìm nguồn

Hiển thị chủ đề tìm, khoảng thời lượng, nền tảng ưu tiên, kết quả Muse gửi và trạng thái đã lấy được file hay chưa. Mỗi ứng viên có ảnh, tiêu đề, link, thời lượng, lý do chọn, cờ chưa xác minh và trạng thái trùng.

| Nút | Hành vi |
|---|---|
| **Lưu tiêu chí tìm** | Xuất bản cấu hình tìm kiếm cho lượt sau |
| **Tạo yêu cầu tìm kiếm** | Tạo yêu cầu trong backend; hiện rõ nếu đang chờ Muse lấy yêu cầu |
| **Mở Muse** | Mở nơi người dùng cần giao việc hoặc xử lý yêu cầu bên Muse |
| **Chọn video này** | Gán vào một vị trí hoặc tạo tác vụ thủ công |
| **Loại khỏi gợi ý** | Lưu lý do loại, tránh chọn lại theo phạm vi người dùng chọn |
| **Kiểm tra lấy file** | Thực hiện bước kiểm tra nguồn; không coi là đã dịch |

Nút “Tạo yêu cầu tìm kiếm” không được làm người dùng hiểu rằng web có thể đánh thức Muse tức thì nếu cơ chế đó chưa được xác minh.

### 9.5. Hàng đợi

Mỗi dòng có tên, loại, ngày kế hoạch, bước hiện tại, phần đã xong, thời điểm hoạt động gần nhất, chi phí và trạng thái chờ. Nếu chưa tính được phần trăm hoặc thời gian còn lại thì chỉ hiện bước; không hiển thị số ước lượng như số đo thực.

Các nút: **Xem chi tiết**, **Tạm dừng**, **Tiếp tục**, **Hủy**, **Thử lại bước lỗi**, **Đổi nguồn**. Hủy không bảo đảm hoàn tiền các lời gọi API đã gửi; các file đã có được giữ theo chính sách.

### 9.6. Chi tiết video và trình sửa

Các tab: Tổng quan · Lời gốc & bản dịch · Âm thanh · Phụ đề · Phiên bản · Nhật ký · Chi phí.

- Trình phát video gắn với từng đoạn lời.
- Bảng lời gốc/Việt theo thời gian, tìm kiếm và đánh dấu chỗ chưa chắc.
- Nút **Sửa câu**, **Lưu bản nháp**, **Nghe đoạn**, **Tạo lại tiếng đoạn**, **Áp dụng thuật ngữ**, **Xuất phiên bản mới**.
- Nút **Tải MP4**, **Tải SRT**, **Tải tiếng Việt**, **Tải bản dịch**, **Mở link gốc**.
- Khi sửa, hiển thị kết quả nào đã cũ và cần tạo lại; không để người dùng nhầm đang nghe câu mới trong video cũ.

### 9.7. Thư viện thành phẩm

Bộ lọc: ngày, dài/ngắn, chủ đề, nguồn, trạng thái kiểm tra, giọng và phiên bản. Mỗi thẻ có ảnh đại diện, thời lượng, dung lượng, ngày xong, nguồn và nút xem/tải.

Các nút: **Xem**, **Tải xuống**, **Mở chi tiết**, **Giữ lâu dài**, **Tạo phiên bản mới**, **Chuyển vào thùng rác**, **Khôi phục**. Thư viện riêng tư theo mặc định. Chia sẻ công khai chỉ có khi người dùng chủ động tạo và xác nhận phạm vi chia sẻ.

### 9.8. Quản lý Skill

Danh sách skill và trạng thái xuất bản. Trang sửa có mô tả, hướng dẫn, tài liệu, đầu vào/đầu ra, ví dụ và lịch sử.

| Nút | Hành vi |
|---|---|
| **Thêm skill** | Tạo bản nháp |
| **Nhập Markdown** | Nhập nội dung hướng dẫn; không chạy mã kèm theo |
| **Nhân bản** | Tạo biến thể từ một phiên bản |
| **Chạy thử trên mẫu** | Dự toán trước, thử trên đoạn ngắn, không thay cấu hình đang chạy |
| **Xuất bản** | Tạo phiên bản có hiệu lực cho công việc mới |
| **Ngừng dùng** | Không áp dụng cho công việc mới |
| **Khôi phục phiên bản** | Tạo bản mới từ nội dung cũ |
| **Xuất Markdown** | Tải hướng dẫn ra để lưu riêng |

### 9.9. Lịch tự động

Cấu hình ngày chạy, múi giờ, giờ tìm nguồn, chỉ tiêu dài/ngắn, chủ đề, hạn mức, nguồn ưu tiên và hành vi khi thiếu video.

Các nút: **Lưu lịch**, **Bật**, **Tạm dừng**, **Xem lịch sắp tới**, **Xem hướng dẫn đồng bộ Muse**, **Ghi nhận lịch Muse đã thiết lập**, **Chạy thử bằng nguồn có sẵn**. Có nhãn riêng “đã đồng bộ có kiểm chứng” và “người dùng ghi nhận, chưa thử”.

### 9.10. Tài khoản & quyền

Danh sách dịch vụ, tài khoản đã che định danh, mục đích, quyền, ngày kết nối, lần thử và hạn dùng nếu biết. Các nút: **Kết nối**, **Đăng nhập lại**, **Kiểm tra kết nối**, **Xem quyền**, **Thu hồi quyền**, **Ngắt kết nối**. Không hiển thị mật khẩu, token hoặc khóa đầy đủ sau khi lưu.

### 9.11. Chi phí và cài đặt

Chi phí có bộ lọc ngày/video/bước/model, phân biệt đã ghi nhận, đang dự phòng và ước tính. Các nút: **Đặt hạn mức**, **Xuất báo cáo**, **Xem tác vụ tốn phí**.

Cài đặt gồm chất lượng, phụ đề, âm thanh gốc, lưu trữ, thông báo và chính sách thử lại. Mỗi lần thay đổi phải ghi rõ áp dụng cho việc mới hay cả hàng đợi chưa bắt đầu.

## 10. Tài khoản, đăng nhập và yêu cầu cho phép

### 10.1. Nguyên tắc trải nghiệm

Người dùng đồng ý kết nối các tài khoản cần dùng. Mỗi kết nối vẫn có mục đích và phạm vi cụ thể. Khi cần đăng nhập hoặc cấp quyền mới, hệ thống giải thích rồi hỏi; không hiểu “dùng tài khoản của tôi” là cho phép mọi hành động trên tài khoản đó.

### 10.2. Những tài khoản có thể cần

| Tài khoản/dịch vụ | Dùng để làm gì | Cách kết nối đề xuất |
|---|---|---|
| Muse | Tìm kiếm, thực hiện lượt tìm theo lịch | Đăng nhập trong Muse và thiết lập connector đã kiểm chứng |
| Gemini API | Xử lý ngôn ngữ, tạo tiếng | Khóa API trong kho bí mật của backend |
| Nền tảng video nguồn | Đọc nội dung mà tài khoản có quyền truy cập | OAuth hoặc phiên trình duyệt riêng theo khả năng nền tảng |
| Kho lưu trữ tùy chọn của người dùng | Sao lưu/xuất thành phẩm | OAuth hoặc khóa giới hạn vào nơi lưu đã chọn |

Chỉ yêu cầu tài khoản khi có nhu cầu cụ thể. Việc lưu mặc định trên máy chủ không bắt buộc người dùng phải thêm một tài khoản Drive hay dịch vụ thứ ba.

### 10.3. Nội dung một yêu cầu cho phép

Mỗi yêu cầu có: dịch vụ và tên miền; video/tác vụ liên quan; lý do; thao tác muốn làm; dữ liệu sẽ gửi/đọc; tài khoản dự kiến; thời hạn; nơi cần thao tác; mức phạm vi có thể cấp; nút đồng ý và từ chối. Người dùng có thể xem thông tin trước khi quyết định.

Ví dụ hiển thị:

> **Cần đăng nhập nguồn video**  
> Video: [tiêu đề hoặc link]. Dịch vụ yêu cầu đăng nhập để xem nội dung. Bạn có muốn mở phiên đăng nhập cho nguồn này không? Công việc sẽ chờ; các video khác đủ điều kiện tiếp tục.

Các lựa chọn phù hợp với dịch vụ: **Mở đăng nhập**, **Cho phép tác vụ này**, **Cho phép phạm vi này trong thời hạn…**, **Từ chối**, **Đổi nguồn**. Không hiển thị lựa chọn mà dịch vụ thực tế không hỗ trợ.

### 10.4. Quy trình đăng nhập

1. Tạm dừng đúng bước cần quyền, giữ kết quả trước đó.
2. Mở trang đăng nhập chính thức hoặc phiên trình duyệt được kiểm soát dành riêng cho nguồn.
3. Người dùng trực tiếp nhập mật khẩu, mã OTP, quét QR hoặc hoàn thành xác minh.
4. Lưu token/phiên bằng cơ chế bảo vệ phù hợp và liên kết với tài khoản chủ web.
5. Kiểm tra lại đúng thao tác đã được cấp quyền.
6. Tiếp tục tác vụ, không bắt đầu lại các bước tính phí đã hoàn thành.

Không yêu cầu dán mật khẩu, cookie hay OTP vào prompt, file skill hoặc bản dịch. Phiên đăng nhập nằm trong Muse không được mặc nhiên coi là có sẵn trên backend; hai nơi này là các môi trường khác nhau.

### 10.5. Quyền được ghi nhớ

Đề xuất hỗ trợ quyền một lần, cho công việc, hoặc phạm vi/tài khoản có thời hạn nếu nền tảng cho phép. Mọi quyền có nhật ký và có thể thu hồi. Quyền “luôn cho phép” chỉ hiện khi đã xác nhận nền tảng hỗ trợ đúng thao tác; không tự nới quyền để né một yêu cầu đang chờ.

Quy tắc phân quyền của Muse do Muse thực thi. Web không thể bảo đảm bỏ yêu cầu duyệt của Muse bằng cài đặt trong web. [Quyền của Muse](https://www.meta.com/en-gb/help/superintelligence/1385290430137537/)

### 10.6. Hết hạn, từ chối và thu hồi

Hết hạn thì hỏi đăng nhập lại, không thử mật khẩu tự động. Từ chối thì dừng thao tác đó; có thể đổi nguồn theo chính sách đã chọn. Thu hồi thì chặn bước mới dùng quyền đó, hủy/thu hồi token khi dịch vụ hỗ trợ; các file thành phẩm đã có vẫn giữ theo chính sách và chỉ người dùng được xem.

### 10.7. Phát sinh ngoài phạm vi

Các yêu cầu mua gói, thanh toán, thêm quyền tài khoản, chia sẻ file ra ngoài hoặc đăng công khai phải hỏi riêng. Việc cho phép dịch video không tự cấp quyền đăng bài, gửi tin nhắn hoặc thanh toán trên tài khoản nguồn.

## 11. Nơi lưu video và chính sách lưu trữ

### 11.1. Quyết định đề xuất

**Video thành phẩm lưu trong kho đối tượng riêng tư của hệ thống, được mở qua trang Thư viện.** Cơ sở dữ liệu lưu thông tin và đường dẫn nội bộ, không chứa nguyên tệp video. Máy xử lý dùng ổ tạm cho tải, cắt và render; thành phẩm phải được tải lên kho bền vững trước khi ghi “Hoàn thành”.

Người dùng có thể tải về máy. Đồng bộ sang Drive hoặc kho cá nhân khác là tùy chọn cần kết nối tài khoản và cấp quyền riêng.

### 11.2. Các loại dữ liệu

| Dữ liệu | Nơi lưu đề xuất | Thời hạn mặc định đề xuất |
|---|---|---|
| Link nguồn, metadata, lịch sử công việc | Cơ sở dữ liệu | Cùng vòng đời công việc |
| File video gốc đã tải | Kho riêng khu vực nguồn | 7 ngày sau khi công việc kết thúc |
| Audio gốc tách ra, đoạn làm việc | Kho trung gian/ổ tạm | 7 ngày sau khi công việc kết thúc |
| Audio Việt từng đoạn | Kho riêng khu vực audio | 14 ngày sau khi công việc kết thúc |
| MP4 cuối và file xuất riêng | Kho riêng khu vực thành phẩm | 90 ngày; cho phép đánh dấu Giữ lâu dài |
| Lời gốc, dịch, SRT, skill snapshot | Dữ liệu/file riêng của công việc | Theo thời hạn thành phẩm |
| File tải sang Gemini | Phía dịch vụ AI theo API/chính sách thực tế | Theo dõi thời hạn; yêu cầu xóa khi hỗ trợ và không còn cần |
| Khóa, token, phiên đăng nhập | Kho bí mật riêng | Đến khi hết hạn hoặc bị thu hồi |

Các thời hạn này chưa phải cấu hình người dùng đã chọn. Trước khi bật tự động, màn hình thiết lập phải cho xem và sửa. Có thông báo trước khi xóa thành phẩm hết hạn.

### 11.3. Cấu trúc lưu dự kiến

Mỗi chủ tài khoản có không gian riêng. Bên trong là mã công việc; dưới đó có vùng nguồn, bản chép lời, bản dịch, audio Việt, phụ đề, thành phẩm theo phiên bản và báo cáo kiểm tra. Tên hiển thị có thể dùng tiêu đề video; đường dẫn vật lý dùng mã ổn định để tránh trùng tên và ký tự không hợp lệ.

### 11.4. Xem và tải

Trang Thư viện yêu cầu đăng nhập web. Link phát/tải có thời hạn hoặc được phục vụ qua cơ chế xác thực; không tự tạo URL công khai vĩnh viễn. Ngắt kết nối Muse không làm mất thư viện của chủ web.

### 11.5. Khi xóa file gốc hoặc audio trung gian

Vẫn xem được MP4 cuối. Tuy nhiên, sửa và render lại có thể cần lấy lại nguồn hoặc tạo lại tiếng. Giao diện phải chỉ rõ tài nguyên nào còn, tài nguyên nào đã hết hạn và ước tính phí phát sinh trước khi chạy lại. Link gốc còn trong hồ sơ không bảo đảm video nguồn vẫn tồn tại.

### 11.6. Dung lượng và dọn dẹp

Hiển thị dung lượng theo nguồn, trung gian, thành phẩm và phiên bản cũ. Đề xuất bắt đầu với ngưỡng dung lượng cấu hình theo nhu cầu thực, đo trên bộ video thử trước khi mua gói lớn. Công thức dự toán: dung lượng xấp xỉ = thời lượng × bitrate ÷ 8, cộng audio, file nguồn, bản render tạm và các phiên bản.

Với mặc định 1 video dài và 3 video ngắn 1–3 phút, sản lượng khoảng 33–69 phút/ngày. Nếu trung bình 4 Mb/giây, riêng 30 ngày thành phẩm khoảng 30–62 GB, chưa gồm file gốc và trung gian. Đây là phép tính minh họa, không phải dung lượng cố định của mọi video.

Khi gần đầy, thông báo và dọn dữ liệu hết hạn theo chính sách. Khi không đủ chỗ an toàn cho bước tiếp theo, giữ trạng thái “Chờ dung lượng”; không âm thầm xóa thành phẩm đang được giữ lâu dài.

### 11.7. Sao lưu và xóa

Sao lưu cơ sở dữ liệu, phiên bản skill và thông tin ánh xạ file theo lịch. Chính sách bản sao của video phải được nêu trong cài đặt và tính vào phí. Chuyển thùng rác đề xuất có 7 ngày khôi phục; xóa vĩnh viễn cần xác nhận. Lịch xóa cần cho biết dữ liệu có thể còn trong bản sao lưu đến kỳ hết hạn, không tuyên bố xóa tức thì ở mọi nơi.

## 12. Trạng thái và xử lý sự cố

### 12.1. Trạng thái công việc

| Trạng thái hiển thị | Ý nghĩa | Cách tiếp tục |
|---|---|---|
| Chờ nguồn | Chưa có link hợp lệ | Muse tìm hoặc người dùng nhập link |
| Chờ kiểm tra | Đã có link, chưa xác minh | Bộ kiểm tra nguồn |
| Cần đăng nhập | Có bằng chứng nguồn cần phiên | Người dùng đăng nhập |
| Cần cho phép | Có hành động chưa được cấp quyền | Người dùng duyệt/từ chối |
| Trong hàng đợi | Đủ điều kiện, chờ tài nguyên | Worker nhận việc |
| Đang lấy video | Đang tải/nhập nội dung | Kiểm tra xong file |
| Đang lấy lời | Phụ đề/chép lời | Có bản lời hợp lệ |
| Đang dịch | Xử lý ngôn ngữ | Bản dịch đủ đoạn |
| Đang tạo tiếng | Sinh audio từng đoạn | Audio và timeline hợp lệ |
| Đang xuất video | Render | Có file đầu ra |
| Đang kiểm tra | Kiểm tra media/nội dung | Đạt hoặc đưa ngoại lệ |
| Hoàn thành | File bền vững đã lưu và kiểm tra đạt | Xem/tải |
| Chờ ngân sách | Không đủ hạn mức cho bước kế | Tăng hạn mức có xác nhận hoặc chờ kỳ mới |
| Chờ dung lượng | Không đủ chỗ | Dọn/mở rộng có quyết định |
| Cần kiểm tra thủ công | Lỗi nội dung vượt quy tắc tự sửa | Người dùng xử lý |
| Tạm dừng | Đang dừng tạo bước mới | Tiếp tục |
| Thất bại | Đã hết lượt tự thử | Thử lại có chọn lọc/đổi nguồn |
| Đã hủy | Người dùng hủy việc | Tạo bản chạy mới khi muốn |

Trạng thái chờ đăng nhập/quyền có thể xuất hiện ở nhiều bước, không chỉ trước tải. Luôn giữ thông tin bước cần tiếp tục.

### 12.2. Thử lại và chi phí không chắc chắn

Đề xuất tự thử tối đa 2 lần sau lỗi tạm thời, có thời gian lùi và chỉ khi còn ngân sách. Lỗi quyền, đăng nhập, nguồn không hỗ trợ hoặc bị từ chối không được thử mù lặp lại.

Nếu API đã nhận việc nhưng timeout trước khi backend nhận kết quả, trạng thái chi phí có thể chưa rõ. Ưu tiên đối chiếu bằng mã yêu cầu hoặc trạng thái từ nhà cung cấp nếu có. Nếu không thể đối chiếu, giữ dự phòng chi phí và áp dụng chính sách thử lại có giới hạn; không cam kết rằng retry không bao giờ tính phí lần hai.

### 12.3. Sửa phần nào chạy lại phần đó

- Lỗi tải: thử nguồn/tải, chưa phát sinh dịch nếu chưa có nội dung.
- Lỗi một đoạn dịch: xử lý đoạn và các phần ngữ cảnh thực sự bị ảnh hưởng.
- Lỗi TTS một đoạn: tạo lại đoạn đó; giữ audio tốt.
- Lỗi render: dùng lại các file đã tạo.
- Khởi động lại máy chủ: đối chiếu tiến độ, khóa công việc và file đã lưu trước khi nhận lại tác vụ.

## 13. Quy tắc nghiệp vụ

| Mã | Quy tắc |
|---|---|
| BR-01 | Chỉ tính vào chỉ tiêu ngày khi thành phẩm đã lưu bền vững và kiểm tra đạt. |
| BR-02 | Mặc định 1 dài và 3 ngắn; người dùng đổi thành 2 ngắn thì không tự tạo video thứ ba. |
| BR-03 | Mỗi vị trí có mã duy nhất; gửi lại một sự kiện không tự tạo thêm công việc. |
| BR-04 | Chuẩn hóa link và mã video/tập để chống trùng; có thêm đối chiếu file sau tải khi khả thi. |
| BR-05 | Chỉ tạo lại nguồn đã làm khi người dùng chủ động chọn phiên bản mới hoặc cho phép trong cấu hình. |
| BR-06 | Dán link không bỏ qua quyền truy cập, nguồn không hỗ trợ hoặc giới hạn tài khoản. |
| BR-07 | Việc mới chụp phiên bản skill; thay skill không làm nửa đầu/nửa cuối video dùng quy tắc khác nhau. |
| BR-08 | Chỉ gửi dữ liệu và dùng tài khoản trong phạm vi được cấp cho công việc. |
| BR-09 | Thiếu quyền thì hỏi, lưu tiến độ và cho việc độc lập tiếp tục. |
| BR-10 | Video bị chặn không được tự coi là có thể xử lý chỉ vì Muse mô tả được trang. |
| BR-11 | Thiếu nguồn thì thử ứng viên khác trong giới hạn; không lấy lại thành phẩm cũ để báo đủ chỉ tiêu. |
| BR-12 | Hết ngày chưa đủ thì ghi thiếu. Đề xuất mặc định không tự dồn sang ngày sau. |
| BR-13 | Công việc đã chạy qua nửa đêm vẫn thuộc kế hoạch ban đầu, trừ khi người dùng gán lại. |
| BR-14 | Video thủ công không mặc định làm tăng hoặc thay chỉ tiêu tự động. |
| BR-15 | Dừng/hủy không bảo đảm dừng ngay lời gọi API đang thực thi; chỉ dừng được những bước chưa gửi. |
| BR-16 | Ngân sách được giữ chỗ trước bước có phí, tính cả công việc chạy song song. |
| BR-17 | Trạng thái Hoàn thành không được đặt chỉ từ câu trả lời của AI. |
| BR-18 | Khi tự động hóa đang tắt, sự kiện trễ từ Muse được ghi nhận nhưng không tự tạo bước mới. |
| BR-19 | Bản đầu không tự đăng thành phẩm, mua gói hoặc gửi tin cho người khác. |
| BR-20 | Mọi ngoại lệ hiển thị lý do, bước bị ảnh hưởng, nơi cần thao tác và cách tiếp tục. |

### 13.1. Chọn ứng viên tự động

Ưu tiên theo thứ tự: nguồn lấy file được và có quyền dùng; đúng chủ đề; đúng khoảng thời lượng; chưa trùng; lời nói đủ rõ; chất lượng hình phù hợp. Mức phổ biến chỉ là tiêu chí tùy chọn khi có dữ liệu xác minh. Hệ thống không bịa lượt xem hoặc điểm chất lượng để lấp trường trống.

### 13.2. Nhiều tập và video vượt giới hạn

Nếu là chuỗi nhiều tập thì phải định danh từng tập. Video dài hơn 60 phút mặc định không tự cắt; đưa sang yêu cầu chọn xử lý nguyên, chọn đoạn hoặc đổi nguồn. Chỉ tự cắt khi người dùng đã bật quy tắc chọn đoạn rõ ràng.

### 13.3. Phụ đề và chữ trên hình

SRT rời có thể thay bằng bản Việt khi render theo cấu hình. Phụ đề Trung đã nằm trong khung hình không tự biến mất khi thêm tiếng Việt. Xóa/che/thay chữ trên hình là chức năng riêng; bản đầu phải hiện trạng thái này để tránh hiểu nhầm.

### 13.4. Tiếng nói chồng lấn và nhiều nhân vật

Với một giọng thuyết minh, có thể đọc lại nội dung theo thứ tự mốc thời gian; phải phát hiện đoạn chồng lấn khó xử lý. Không tự hứa tái hiện từng nhân vật hoặc khớp khẩu hình. Khi cần giữ hội thoại nhiều người, ghi là yêu cầu mở rộng có tiêu chí riêng.

## 14. Dữ liệu và hợp đồng kết nối dự kiến

Phần này mô tả dữ liệu nghiệp vụ cần có, chưa phải API đã được xây hoặc khả năng Muse đã được kiểm chứng.

### 14.1. Các nhóm dữ liệu

| Nhóm | Trường cần lưu chính |
|---|---|
| Kế hoạch ngày | Chủ tài khoản, ngày địa phương, múi giờ, phiên bản cấu hình, chỉ tiêu, trạng thái |
| Vị trí video | Mã vị trí, loại dài/ngắn, thứ tự, ứng viên, nguồn được chọn, công việc đang gán |
| Nguồn | URL nhận vào, URL chuẩn, nền tảng, mã video/tập, tiêu đề, tác giả, thời lượng, mức xác minh |
| Công việc | Mã công việc, nguồn, ngày/vị trí nếu có, trạng thái, bước, snapshot skill/model/giọng, ngân sách |
| Đoạn lời | Mã đoạn, thời gian gốc, người nói nếu có, lời gốc, bản dịch, cờ chất lượng, phiên bản |
| Audio đoạn | Đoạn lời tương ứng, cấu hình, file, thời lượng đo được, chi phí, kết quả kiểm tra |
| Tài sản | Loại file, kho lưu, dung lượng, thời hạn, chủ sở hữu, phiên bản, checksum nếu có |
| Kết nối | Dịch vụ, định danh tài khoản che bớt, tham chiếu bí mật, scope, trạng thái, thời hạn nếu biết |
| Yêu cầu quyền | Công việc, thao tác, mục đích, nơi xử lý, trạng thái, quyết định, thời hạn |
| Nhật ký và phí | Sự kiện, bước, mã nhà cung cấp, thời gian, phí ước tính/đã ghi nhận/chưa rõ |

### 14.2. Công cụ web cung cấp cho Muse

- **Lấy ngữ cảnh tìm kiếm:** trả kế hoạch hiện tại, tiêu chí và vị trí thiếu; không trả khóa Gemini hay bí mật tài khoản nguồn.
- **Gửi ứng viên:** nhận danh sách nguồn cùng mã kế hoạch, vị trí và mã sự kiện; trả các nguồn được nhận, bị trùng hoặc bị từ chối.
- **Xem trạng thái tiếp nhận:** cho Muse biết việc gửi đã được ghi, không cần chờ render hàng giờ.
- **Báo trở ngại:** nhận loại lỗi và liên kết hướng dẫn xử lý nếu Muse/cơ chế tích hợp hỗ trợ báo; không giả định mọi thông báo nội bộ Muse đều xuất được.

Đầu vào phải được xác thực với quyền chỉ dành cho chủ web. Connector chỉ được thao tác với kế hoạch của chủ tài khoản đó và phạm vi tìm kiếm đã cấp. Phải có mã chống gửi trùng và giới hạn số lượng ứng viên.

### 14.3. Xác nhận nhận việc

Backend trả mã xác nhận sau khi dữ liệu đã ghi bền vững. Nếu Muse không nhận được phản hồi và gửi lại cùng mã sự kiện, backend trả kết quả cũ. Điều này chống tạo công việc trùng ở phía web; không đồng nghĩa bảo đảm mỗi nhà cung cấp AI chỉ tính phí đúng một lần trong mọi lỗi mạng.

### 14.4. Theo dõi và thông báo

Giao diện lấy tiến độ qua kênh cập nhật hoặc tải trạng thái định kỳ. Thông báo mặc định nằm trong web; kênh email/ứng dụng khác chỉ bật sau khi người dùng chọn và kết nối. Thông báo đăng nhập/quyền phải dẫn đến đúng nơi; không đưa token hoặc dữ liệu nhạy cảm vào nội dung thông báo.

## 15. Chi phí và kiểm soát ngân sách

### 15.1. Những khoản chi cần tách

1. Tài khoản/gói Muse và hạn mức của gói.
2. Gemini xử lý đầu vào, dịch, kiểm tra và tạo tiếng.
3. Máy xử lý video và thời gian render.
4. Lưu trữ, truyền tải và sao lưu.
5. Dịch vụ bổ sung nếu được chấp thuận: ASR/căn thời gian/tách lời gốc.
6. Chi phí phát triển và vận hành ứng dụng, không phải chi phí mỗi video.

### 15.2. Cách dự toán

Phí dự kiến của công việc = xử lý lời + dịch + tạo tiếng + kiểm tra + media + lưu/truyền + dự phòng lỗi. Phí AI phụ thuộc model, lượng token, thời lượng tiếng thật và số lần gọi lại; không chỉ phụ thuộc thời lượng hình.

Trước khi lấy nội dung chỉ có dự toán thô. Sau khi có thời lượng, lời và cấu hình model thì cập nhật khoảng dự toán. Trong khi chạy ghi nhận usage thực có; phần chưa có usage không được hiển thị như hóa đơn chính xác. Cập nhật giá model tại thời điểm triển khai từ [bảng giá Gemini](https://ai.google.dev/gemini-api/docs/pricing).

### 15.3. Các mức đã trao đổi

Các con số 15.000–35.000đ/30 phút và 30.000–70.000đ/60 phút trong cuộc trao đổi trước chỉ là ước tính tham khảo cho cấu hình AI tiết kiệm, chưa đo trên quy trình này và chưa gồm mọi hạng mục vận hành. Không dùng chúng làm cam kết giá hay hạn mức tự động mà người dùng chưa xác nhận.

Trước khi bật lịch sản xuất, cần đo ít nhất một video ngắn, một video 30 phút và một video 60 phút; ghi giá từng bước, số lần thử lại và thời gian xử lý. Từ đó mới tính ngân sách ngày/tháng cho sản lượng thực tế.

### 15.4. Cơ chế hạn mức

- Hạn mức công việc, ngày và tháng; chỉ có hiệu lực sau khi chủ web chọn.
- Đặt chỗ ngân sách trước bước có phí để nhiều worker không cùng tiêu hết phần còn lại.
- Không tự chuyển model đắt hơn hoặc mua thêm gói khi chạm giới hạn.
- Thông báo ở mức cảnh báo cấu hình; dừng bước mới khi không đủ tiền dự phòng.
- Tác vụ đang thực hiện và usage nhà cung cấp cập nhật chậm có thể khiến hóa đơn thực khác số hiển thị tức thời; cần có khoảng dự phòng.
- Muốn tăng hạn mức: hiển thị mức cũ, mới, phạm vi và thời hạn, chờ người dùng cho phép.

## 16. Kiến trúc và phương án triển khai

### 16.1. Phương án ưu tiên: Muse tìm nguồn, backend sản xuất

Web giao diện → backend và kho skill → hàng đợi → Gemini/công cụ media → kho thành phẩm. Muse gửi nguồn vào backend qua connector; không đặt toàn bộ chuỗi xử lý dài trong một cuộc trò chuyện Muse.

Ưu điểm: tận dụng tài khoản Muse; trạng thái, file và phí tập trung; chạy lại từng phần; hỗ trợ cả dán link và tự tìm. Đổi lại, phần tìm kiếm phụ thuộc khả năng lịch, connector và quyền thực tế của Muse.

Đây là hướng đề xuất dựa trên mong muốn người dùng, chưa được coi là tích hợp đã đạt trước bài thử.

### 16.2. Phương án hoạt động với link có sẵn

Backend tự xử lý hàng đợi link người dùng nhập và gọi Gemini đến thành phẩm. Phương án này là chức năng cốt lõi độc lập, không phải bằng chứng rằng yêu cầu tự tìm nguồn đã hoàn thành. Trong lúc Muse chưa kiểm chứng, vẫn có thể thiết kế/xây phần này sau khi người dùng cho phép bắt đầu lập trình.

### 16.3. Phương án thay thế nếu Muse không vượt bài thử

Giữ nguyên web, skill, Gemini và kho file; thay bộ tìm nguồn bằng công cụ tìm kiếm/trình duyệt/API do backend điều phối. Phương án thay thế có chi phí, điều kiện tài khoản và công cụ khác, cần người dùng thống nhất trước khi làm. Không âm thầm đổi sang phương án này rồi nói vẫn đang dùng tài khoản Muse như kế hoạch ban đầu.

### 16.4. Công nghệ gợi ý

Next.js cho giao diện; Python cho xử lý media; FFmpeg cho thao tác video/audio; cơ sở dữ liệu quan hệ cho nghiệp vụ; hàng đợi tác vụ bền vững; kho đối tượng riêng tư cho file; kho bí mật cho khóa/phiên. Đây là lựa chọn đề xuất, phiên bản và nhà cung cấp cụ thể do giai đoạn lập kế hoạch kỹ thuật quyết định.

Giao diện và xử lý dài chạy tách nhau. Đóng tab không dừng công việc. Để tắt máy cá nhân mà vẫn chạy, backend/worker phải online trên máy chủ phù hợp.

### 16.5. Trách nhiệm bảo trì

Theo dõi thay đổi model, giá, quyền nền tảng, lỗi tải và dung lượng. Một nguồn ngừng hoạt động phải được đánh dấu để ngừng chọn tự động; không làm hỏng các nguồn khác. Có công cụ kiểm tra định kỳ kết nối và cảnh báo trước ngày chạy khi có thể.

## 17. Thứ tự thực hiện và tiêu chí nghiệm thu

### 17.1. Cổng kiểm chứng Muse trước khi xây đầy đủ

**Đây là bước chưa làm.** Có thể dùng một nơi nhận dữ liệu thử có sẵn với nhật ký, không cần viết ứng dụng hoàn chỉnh. Tạo kết nối, cấp quyền hoặc đặt lịch thật phải được người dùng đồng ý với hành động cụ thể.

| Bài thử | Điều kiện đạt | Bằng chứng |
|---|---|---|
| Kết nối | Muse gọi được công cụ trên nơi nhận | Nhật ký cuộc gọi hợp lệ |
| Tìm nguồn | Muse tìm video theo khoảng thời lượng | Link mở được, metadata có đối chiếu |
| Gửi nguồn | Bên nhận lưu được link và thông tin | Bản ghi thật, không chỉ câu trả lời Muse |
| Đặt lịch | Đến giờ tác vụ tự thực hiện | Mốc thời gian và Activity log |
| Không cần tương tác thường lệ | Không chờ bấm duyệt trong bài thử đã cấp đúng quyền | Trạng thái Muse và thời điểm bên nhận nhận dữ liệu |
| Lần chạy sau | Kết nối và hướng dẫn còn hoạt động | Ít nhất 2 lượt theo lịch, có báo giới hạn của thử nghiệm |
| Trở ngại quyền | Có thể xác định cần xử lý ở đâu | Yêu cầu thật hoặc trạng thái chờ có nguồn chứng minh |

Vượt vài lượt thử chỉ cho phép tiếp tục xây bản thử nghiệm. Độ ổn định hằng ngày cần quan sát thêm; không tuyên bố bảo đảm mọi nguồn hay mọi lần chạy. Nếu không vượt, báo đúng giới hạn và chờ thống nhất phương án ở mục 16.3.

### 17.2. Giai đoạn xây cốt lõi sau khi được phép code

1. Hoàn thiện mô hình công việc, nguồn, skill, kho file và tài khoản.
2. Làm luồng dán link → lấy file → một video ngắn → MP4.
3. Thêm chỉnh bản dịch và tạo lại audio từng đoạn.
4. Mở rộng 30 phút rồi 60 phút; đo chất lượng, thời gian và chi phí.
5. Nối đầu vào từ Muse đã vượt bài thử.
6. Thêm chỉ tiêu ngày, lịch, chống trùng, hạn mức và phục hồi.
7. Hoàn thiện giao diện, thông báo, dọn dữ liệu và khôi phục.

### 17.3. Bộ nghiệm thu nghiệp vụ

- Dán một link hợp lệ, hệ thống nhận nguồn và có thành phẩm mà không yêu cầu tải thủ công.
- Link rút gọn và đoạn chia sẻ được xử lý hoặc báo lỗi rõ.
- Link cần đăng nhập tạo đúng yêu cầu, người dùng đăng nhập xong thì tiếp tục.
- Từ chối quyền không khiến hệ thống vẫn tiếp tục truy cập.
- Video đã làm không tự bị xử lý lại chỉ vì URL có thêm tham số theo dõi.
- Video dài có lời dịch nhất quán và tiếng không lệch tích lũy đáng kể; kiểm tra đầu/giữa/cuối.
- Lỗi một đoạn không khiến toàn bộ video bị tính lại mọi bước.
- Worker bị khởi động lại vẫn phục hồi được trạng thái và không nhân bản công việc.
- Một ngày cấu hình 1 dài + 2 ngắn chỉ nhận đúng 3 thành phẩm vào chỉ tiêu; đổi 3 ngắn thì nhận đúng 4.
- Hai lần gửi nguồn cho cùng vị trí không tạo hai video thành phẩm ngoài ý muốn.
- Ngân sách được tôn trọng với nhiều công việc; hiển thị rõ khoản phí chưa xác nhận.
- Đổi skill giữa lúc chạy không làm công việc đang chạy đổi quy tắc ngầm.
- Video cuối có trong kho bền vững, xem và tải được; dọn ổ tạm không làm mất thành phẩm.
- Tài khoản khác hoặc khách chưa đăng nhập không xem được file riêng.
- Khi tài nguyên nguồn đã hết hạn lưu, thao tác render lại giải thích và dự toán đúng.
- Tắt tự động chặn bước mới; không nói đã xóa lịch Muse khi mới dừng phía web.

### 17.4. Theo dõi chạy thử hằng ngày

Đề xuất quan sát 7 ngày với sản lượng mục tiêu, ghi số ngày đủ chỉ tiêu, số lần cần người dùng xử lý, nguồn lỗi, phí, dung lượng và chất lượng mẫu. Số ngày này là mục tiêu đánh giá ban đầu, không bảo đảm độ tin cậy tuyệt đối. Mọi ngoại lệ phải được thống kê để biết tự động hóa thực tế đến mức nào.

## 18. Ví dụ một ngày sử dụng

### 18.1. Ngày thông thường

Người dùng đã chọn chủ đề “khám phá thiên nhiên”, 1 dài và 3 ngắn, giọng Việt cố định, phụ đề Việt và hạn mức ngày. Trước giờ chạy có một link ngắn đã nhập vào lịch.

Đến lịch, backend có kế hoạch ngày. Muse đọc các vị trí thiếu, tìm ứng viên cho video dài và hai video ngắn còn lại rồi gửi về. Backend kiểm tra file và tự sản xuất; video ngắn có thể xuất trước. Thư viện cập nhật từng video; khi đủ, tổng quan hiện 1/1 dài và 3/3 ngắn. Người dùng chỉ cần mở xem hoặc tải về.

### 18.2. Một video yêu cầu đăng nhập

Trong lúc lấy nguồn dài, nền tảng yêu cầu đăng nhập. Công việc dài chuyển “Cần đăng nhập”; ba video ngắn đủ điều kiện vẫn chạy. Người dùng bấm “Mở đăng nhập”, đăng nhập chính thức và cho phép phạm vi đọc cần thiết. Backend hoặc Muse thực hiện lại đúng phần nguồn thuộc môi trường của mình. Nếu đã lấy được file, các bước dịch và render tự tiếp tục.

### 18.3. Muse cần duyệt connector

Đến lịch nhưng Muse chờ duyệt gửi nguồn. Nếu tích hợp báo được, web hiện “Cần duyệt tại Muse”; nếu không, web chỉ ghi chưa nhận nguồn và nhắc kiểm tra. Người dùng xử lý bên Muse. Nếu mỗi ngày vẫn phải duyệt, bài nghiệm thu tự động tìm nguồn chưa đạt; không che tình trạng này bằng cách báo “tự động hoàn toàn”.

### 18.4. Người dùng dán link ngoài lịch

Người dùng dán ba link, bấm “Phân tích link”, kiểm tra thẻ nguồn và đưa vào hàng đợi theo cấu hình đã lưu. Hệ thống tự dịch và xuất. Các video này nằm trong thư viện nhưng không làm thay đổi chỉ tiêu ngày nếu chưa gán vào kế hoạch.

## 19. Những lựa chọn còn mở

| Lựa chọn | Tạm đề xuất | Khi nào cần chốt |
|---|---|---|
| Chủ đề/chất giọng chính | Chưa suy đoán thay người dùng | Trước thử nội dung thực |
| Giờ chạy | 07:00 UTC+7 là ví dụ | Trước tạo lịch thật |
| 2 hay 3 video ngắn | Mặc định 3, chỉnh được | Khi bật kế hoạch ngày |
| Độ dài ngắn | 1–3 phút | Trước thử lựa chọn nguồn |
| Video ngắn độc lập hay cắt từ dài | Độc lập | Trước thêm chức năng cắt highlight |
| Nguồn đầu tiên | Chọn một nền tảng lấy file ổn định sau kiểm chứng | Trước triển khai bộ lấy nguồn |
| Model Gemini/giọng | Chọn theo thử nghiệm chất lượng và chi phí | Trước sản xuất tự động |
| Nơi lưu/nhà cung cấp máy chủ | Kho riêng của hệ thống | Trước triển khai thật |
| Thời hạn thành phẩm | 90 ngày; có Giữ lâu dài | Khi thiết lập lưu trữ |
| Hạn mức tiền | Chưa tự gán con số | Sau đo bộ video thử và người dùng chấp thuận |
| Độ tự động của Muse | Chưa xác nhận trên tài khoản | Cổng kiểm chứng đầu tiên |

Những điều chưa chốt được nêu rõ để người phát triển có thể tiếp tục khảo sát và để người dùng phản hồi; không ngầm coi là đã đồng ý.

## 20. Nguồn tham khảo

Đối chiếu tài liệu công khai đến ngày 04/12/2026. Khả năng thực tế còn phụ thuộc tài khoản, khu vực, model và thay đổi dịch vụ. Các nguồn bên tích hợp dưới đây mô tả trải nghiệm của chính tích hợp đó, không đại diện cho mọi tài khoản Muse.

1. [Meta: Custom Connector](https://www.meta.com/en-gb/help/superintelligence/1687253048996149/) — cơ sở cho việc kết nối dịch vụ riêng.
2. [Meta: Tác vụ và nhắc việc theo lịch](https://www.meta.com/en-gb/help/superintelligence/1484325780075655/) — xác nhận có lịch, chưa đủ bảo đảm toàn bộ chuỗi cụ thể.
3. [Meta: Quyền và phê duyệt](https://www.meta.com/en-gb/help/superintelligence/1385290430137537/) — các yêu cầu quyền do Muse thực thi.
4. [Meta: Skills trong Muse](https://www.meta.com/en-gb/help/superintelligence/2797651547267109/) — khác với cơ chế backend tự nạp bộ skill ứng dụng.
5. [Meta: Trình duyệt của Muse](https://www.meta.com/en-gb/help/superintelligence/2124746764949121/) — vai trò truy cập và thực hiện việc trên web.
6. [Google: Đầu vào video cho Gemini](https://ai.google.dev/gemini-api/docs/video-understanding) — cần phân biệt URL hỗ trợ với link trang bất kỳ.
7. [Google: Tạo tiếng nói](https://ai.google.dev/gemini-api/docs/speech-generation) — chọn model và cách điều khiển phù hợp.
8. [Google: Chỉ dẫn hệ thống](https://ai.google.dev/gemini-api/docs/text-generation) — cơ sở nạp hướng dẫn dịch qua backend.
9. [Google: Function calling](https://ai.google.dev/gemini-api/docs/function-calling) — mô hình đề xuất lời gọi, ứng dụng cung cấp khả năng thực hiện.
10. [Google: Bảng giá Gemini](https://ai.google.dev/gemini-api/docs/pricing) — tra lại giá model khi triển khai và vận hành.
11. [Google: Lịch trong Gemini Apps](https://support.google.com/gemini/answer/16316416?hl=en) — tính năng trong ứng dụng, tách với cách web gọi API.
12. [Sprites: Tác vụ Muse theo lịch](https://www.sprites.ai/muse/scheduled-tasks) — một nhà tích hợp công bố luồng dùng connector theo lịch.
13. [Crosswalk: Giới hạn duyệt trong tích hợp Muse](https://crosswalk.to/agents/muse/custom-connector) — ví dụ connector có thể chờ duyệt mỗi lượt.
14. [Agent Liaison Protocol: Thử nghiệm với Muse](https://agentliaisonprotocol.org/docs/guides/connect-an-agent/muse/) — báo cáo có phân biệt phần đã thử và chưa kiểm chứng.

---

**Điểm dừng hiện tại:** Tài liệu phục vụ thống nhất sản phẩm và nghiệp vụ. Chưa tạo ứng dụng, connector, lịch, tài khoản, khóa API hoặc tác vụ tính phí. Việc triển khai chỉ bắt đầu sau khi người dùng yêu cầu; phần Muse phải được kiểm chứng trước khi cam kết tìm nguồn tự động hoàn toàn.
