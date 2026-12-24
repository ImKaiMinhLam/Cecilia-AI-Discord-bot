# Cecilia Studio trên Windows

Cài Python 3.12 có Python Launcher, Node.js 22.12 trở lên và Ollama. Bật Ollama và chạy Setup.cmd để tải mô hình và thư viện. Mở lại bằng Cecilia-Studio.cmd.

- Trong Trò chuyện, nhập câu hỏi rồi bấm **Xem màn hình**. Studio tạm ẩn và chụp một ảnh màn hình chính. Đóng nội dung riêng tư trước khi chụp. Ảnh được chuyển cho Ollama cục bộ. Câu trả lời có thể chứa nội dung trên màn hình.
- Mở Rảnh tay sẽ bật mic kể cả khi đổi tab. Cho phép xem màn hình riêng mỗi phiên nếu cần, rồi nói “nhìn màn hình giúp anh”. Nhận dạng giọng nói có thể nghe nhầm. Nói “ngừng nghe” để dừng mic.
- Trong Xưng hô, chỉnh từng ngữ cảnh và nghe thử giọng Piper. Nhấn Lưu thay đổi.
- Để dùng VTuber, mở VTube Studio, bật API rồi vào tab VTuber và chấp nhận kết nối.
- MyDay dùng chung lịch cục bộ với bot trong cùng tài khoản Windows. Đồng bộ đám mây tùy chọn dùng myday-kai-planner.vercel.app.
- Trong Discord, cấu hình token riêng và ID chủ bot. Bật Message Content Intent trên Discord Developer Portal. Không chia sẻ token hoặc thư mục dữ liệu cá nhân. Chỉ dùng nhạc được phép phát.

Bản mã nguồn không kèm mô hình, tài khoản hoặc dữ liệu lịch.

## Fish Audio
Trong Xưng hô, chọn Khóa Fish, nhập khóa API cá nhân, nghe thử [Cute anime girl](https://fish.audio/m/1df12c4bb692423283fde2bdc7f84093/) rồi lưu. Khóa được lưu trong Windows Credential Manager. Biến môi trường FISH_API_KEY nếu có được ưu tiên. Giọng này gửi văn bản cần đọc, kể cả nội dung trả lời về màn hình và Discord, tới Fish Audio và có thể phát sinh phí. Khi dịch vụ lỗi, Cecilia dùng Piper cục bộ. Chọn lại một giọng Piper để tắt dịch vụ.
