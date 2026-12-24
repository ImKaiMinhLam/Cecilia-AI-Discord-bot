# Cecilia Studio trên Windows

Cài Python 3.12 có Python Launcher, Node.js 22.12 trở lên và Ollama. Bật Ollama và chạy Setup.cmd để tải mô hình và thư viện. Mở lại bằng Cecilia-Studio.cmd.

- Trong Trò chuyện, nhập câu hỏi rồi bấm **Xem màn hình**. Studio tạm ẩn và chụp một ảnh màn hình chính. Đóng nội dung riêng tư trước khi chụp. Ảnh được chuyển cho Ollama cục bộ. Câu trả lời có thể chứa nội dung trên màn hình.
- Mở Rảnh tay sẽ bật mic kể cả khi đổi tab. Cho phép xem màn hình riêng mỗi phiên nếu cần, rồi nói “nhìn màn hình giúp anh”. Nhận dạng giọng nói có thể nghe nhầm. Nói “ngừng nghe” để dừng mic.
- Trong Xưng hô, chỉnh từng ngữ cảnh và nghe thử giọng Piper. Nhấn Lưu thay đổi.
- Để dùng VTuber, mở VTube Studio, bật API rồi vào tab VTuber và chấp nhận kết nối.
- MyDay dùng chung lịch cục bộ với bot trong cùng tài khoản Windows. Đồng bộ đám mây tùy chọn dùng myday-kai-planner.vercel.app.
- Trong Discord, cấu hình token riêng và ID chủ bot. Bật Message Content Intent trên Discord Developer Portal. Không chia sẻ token hoặc thư mục dữ liệu cá nhân. Chỉ dùng nhạc được phép phát.

Bản mã nguồn không kèm mô hình, tài khoản hoặc dữ liệu lịch.

## Trò chuyện qua mic
Sau khi chạy Setup.cmd, đặt bản thu riêng của bạn ở cạnh Cecilia-Studio.cmd với tên Cecilia-Sweet.wav. Dùng giọng được phép sử dụng và bản thu sạch dài từ 3 đến 8 giây. Chạy Discord/Setup-Sweet.cmd một lần khi có mạng để cài [VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS) v3 Turbo ONNX int8 cho CPU có VNNI. Bản thu riêng không đi kèm mã nguồn. Mở lại Studio, chọn Rảnh tay. Whisper, Ollama và VieNeu chạy trên máy sau khi tải đủ mô hình. Mic tạm ngừng khi Cecilia trả lời.

## Trò chuyện trên Discord
Dùng /chat với tin_nhan để trò chuyện, chọn rieng nếu muốn ẩn phản hồi trong máy chủ. Bot giữ tối đa bốn lượt gần nhất trong bộ nhớ theo người, kênh và chế độ riêng tư. Sau 15 phút không trò chuyện, lượt tiếp theo bắt đầu ngữ cảnh mới. /ask dành cho câu hỏi riêng lẻ. Tin nhắn riêng thông thường vẫn hoạt động. Bot không nghe hoặc nói trong kênh thoại. Các lệnh nhạc riêng vẫn có thể phát âm thanh.
