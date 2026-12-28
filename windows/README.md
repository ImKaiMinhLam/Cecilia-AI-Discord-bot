# Cecilia Studio trên Windows

Cài Python 3.12 có Python Launcher, Node.js 22.12 trở lên và Ollama. Bật Ollama và chạy Setup.cmd để tải mô hình và thư viện. Mở lại bằng Cecilia-Studio.cmd.

- Trong Trò chuyện, nhập câu hỏi rồi bấm **Xem màn hình**. Studio tạm ẩn và chụp một ảnh màn hình chính. Đóng nội dung riêng tư trước khi chụp. Ảnh được chuyển cho Ollama cục bộ. Câu trả lời có thể chứa nội dung trên màn hình.
- Mở Rảnh tay sẽ bật mic kể cả khi đổi tab. Cho phép xem màn hình riêng mỗi phiên nếu cần, rồi nói “nhìn màn hình giúp anh”. Nhận dạng giọng nói có thể nghe nhầm. Nói “ngừng nghe” để dừng mic.
- Trong Xưng hô, chỉnh từng ngữ cảnh và nghe thử giọng Piper. Nhấn Lưu thay đổi.
- Để dùng VTuber, mở VTube Studio, bật API rồi vào tab VTuber và chấp nhận kết nối.
- MyDay dùng chung lịch cục bộ với bot trong cùng tài khoản Windows. Đồng bộ đám mây tùy chọn dùng myday-kai-planner.vercel.app.
- Trong Discord, cấu hình token riêng và ID chủ bot. Không chia sẻ token hoặc thư mục dữ liệu cá nhân. Chỉ dùng nhạc được phép phát.

Bản mã nguồn không kèm mô hình, tài khoản hoặc dữ liệu lịch.

## Trò chuyện qua mic
Sau khi chạy Setup.cmd, đặt bản thu riêng của bạn ở cạnh Cecilia-Studio.cmd với tên Cecilia-Sweet.wav. Dùng giọng được phép sử dụng và bản thu sạch dài từ 3 đến 8 giây. Chạy Discord/Setup-Sweet.cmd một lần khi có mạng để cài [VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS) v3 Turbo ONNX int8 cho CPU có VNNI. Bản thu riêng không đi kèm mã nguồn. Mở lại Studio, chọn Rảnh tay. Whisper, Ollama và VieNeu chạy trên máy sau khi tải đủ mô hình. Mic tạm ngừng khi Cecilia trả lời.

## Trò chuyện trên Discord
Dùng /chat với tin_nhan để trò chuyện, chọn rieng nếu muốn ẩn phản hồi trong máy chủ. Bot giữ tối đa bốn lượt gần nhất trong bộ nhớ theo người, kênh và chế độ riêng tư. Sau 15 phút không trò chuyện, lượt tiếp theo bắt đầu ngữ cảnh mới. /ask dành cho câu hỏi riêng lẻ. Tin nhắn riêng thông thường vẫn hoạt động. Bot không nghe hoặc nói trong kênh thoại. Các lệnh nhạc riêng vẫn có thể phát âm thanh.

## Chạy nền và phát nhạc
Bấm X để ẩn Cecilia xuống khay hệ thống Windows. Mở lại bằng biểu tượng chữ C hoặc Cecilia-Studio.cmd. Nhấp phải và chọn **Thoát hẳn Cecilia** để kết thúc. Nếu mic đang bật, ẩn cửa sổ vẫn giữ mic hoạt động. Mặc định token chỉ dùng trong phiên hiện tại. Trong Discord → Lưu token và chạy nền, nhập token và chọn Lưu trên máy để mã hóa bằng Windows DPAPI. Chọn chạy nền khi đăng nhập Windows để tự kết nối. Nếu không bật tự khởi động, lần sau để trống ô token và nhấn Kết nối Discord. Phiên dùng token đã lưu sẽ thử lại sau 10 giây đến 5 phút nếu tiến trình bot dừng ngoài ý muốn. Xóa token đã lưu cũng tắt tự khởi động. Máy cần có mạng và không ngủ.

Chủ bot vào Discord → Thêm bài hát để chép tệp được phép phát vào Music (tối đa 32 MB mỗi tệp, tối đa 20 phút phát). Vào kênh thoại rồi dùng /play với tên hoặc link. Có thể nhập một phần tên không dấu hoặc nhắn “phát bài …”. Với liên kết YouTube và Spotify, bot thử tra tiêu đề qua oEmbed và tìm tệp phù hợp trong Music. Nếu không khớp, bot báo bằng chữ.

- /play xếp bài mới vào cuối danh sách khi đang phát. Giới hạn 50 bài chờ.
- /queue hiện bài đang phát, 12 bài chờ đầu tiên, chế độ lặp và thời gian dừng.
- /skip chuyển bài. /clear xóa phần chờ.
- /loop chọn một bài, cả hàng đợi hoặc tắt.
- /timer phut:30 dừng nhạc và xóa hàng đợi sau 30 phút. Nhập 0 để hủy. Hẹn giờ vẫn chạy khi tạm dừng.
- /stop dừng nhạc, bỏ lặp, hủy hẹn giờ và xóa hàng đợi. /leave rời kênh.

## Liên kết thư viện và tra tên bài
Chạy Lien-ket-nhac.cmd hoặc chọn Liên kết thư viện trong tab Discord. Chỉ chọn thư mục chứa nhạc được phép phát. Các thư mục con cũng được tìm theo tên tệp. Thư mục đồng bộ cần cho phép Windows đọc tệp trên máy. Chỉ ID chủ bot có quyền chọn nhạc từ thư viện.

Khi không có tệp khớp, Cecilia gửi tên bài đến danh mục Apple để tra thông tin. Với các liên kết được hỗ trợ, bot dùng tiêu đề từ oEmbed, thông tin bài hoặc tên trong URL để đối chiếu thư viện. Nếu không có bản phát, các nút mở nền tảng nghe nhạc trên thiết bị người dùng. Bot không lấy luồng nhạc từ trang nghe nhạc. Tìm kiếm trực tuyến cần có mạng.

## Tìm nhạc trên nhiều nền tảng
Dùng `/timnhac tu_khoa: tên bài hoặc URL` hoặc nhắn riêng “tìm bài hát …” khi chưa vào kênh thoại. Cecilia tìm tên bài trên Apple Music và Deezer, trả tối đa bốn kết quả cùng các nút nghe hoặc tìm trên mười nền tảng. Nút tìm kiếm mở trang tra cứu, có thể chưa khớp bản thu bạn muốn. Với đường dẫn khác, Cecilia thử lấy tên bài và nghệ sĩ từ thông tin công khai của trang nhạc. Các trang ẩn thông tin, yêu cầu đăng nhập hoặc chặn truy cập tự động có thể chỉ hiện link gốc.

Lệnh /play nhận tên hoặc đường dẫn. Tên bài hoặc thông tin lấy từ trang có thể được gửi đến hai dịch vụ tra cứu. Bot chỉ phát trong voice từ thư viện được liên kết hoặc tệp âm thanh bạn cung cấp và có quyền phát. Không tải luồng phát của các trang nghe nhạc.

## Phát ngay trong voice
Vào kênh thoại và gõ /play với tên bài. Cecilia chọn bản khớp đầu tiên trong thư viện của chủ bot hoặc trong các tệp bạn đã gửi để phát. Nếu đang phát, bài mới được xếp vào hàng đợi. Khi không có bản phù hợp, /play chỉ báo bằng chữ. Nút mở dịch vụ nghe nhạc dành cho /timnhac.

Với tệp đính kèm để phát, bot nhớ tạm tên và liên kết Discord theo từng người trong bộ nhớ tiến trình, tối đa một giờ hoặc đến khi URL hết hạn, tùy thời điểm nào đến trước. Khởi động lại sẽ xóa danh sách tạm. Nếu muốn dùng lâu dài, hãy liên kết thư viện của bạn.

## Phát từ kho trực tuyến CC0
Vào kênh thoại có Cecilia và nhập `/play Moonlight Sonata`. Discord gợi ý các bản trực tuyến có dấu ♫. Thử Ave Maria, Nocturne, Goldberg Variations, Gymnopedie 1, hoặc Mùa xuân. Không cần tải tệp hay đăng ký khóa API.

Danh mục gồm 126 bản thu nhạc cổ điển do Wikimedia Commons ghi nhận là CC0, bao gồm [Open Goldberg Variations](https://opengoldbergvariations.org/). Tên và liên kết nguồn được lưu trong Discord/open-music.json. Cecilia ưu tiên bản khớp từ thư viện của chủ bot và tệp đã gửi. Nếu chưa có, bot tra danh mục trực tuyến, đọc luồng HTTPS vào bộ nhớ rồi chuyển âm thanh vào kênh Discord. Bot không ghi tệp nhạc xuống ổ đĩa. Danh mục có giới hạn và một số URL có thể ngừng hoạt động.

Kiểm thử từ thư mục Discord bằng `node test_online.cjs --live`. Lệnh dùng một phần luồng CC0 thật và kiểm tra bộ mã hóa, không gửi âm thanh lên Discord.

Danh mục hiện có thêm 11 bài hát Mỹ do [Tom Lehrer](https://www.tomlehrersongs.org/) sáng tác và công bố vào phạm vi công cộng. Thử /play với New Math, Silent E hoặc The Vatican Rag. Đây là các bài hát hài châm biếm. Tổng số bản thu trực tuyến là 137.

## Nhận diện tên bài bằng YouTube Music
Cecilia dùng ytmusicapi 1.12.5 ở vùng Việt Nam để tra tên bài và nghệ sĩ. Khi /play chưa tìm thấy trong thư viện, các tệp đã gửi hoặc kho công cộng, bot gửi tên tìm kiếm đến YouTube Music và đối chiếu thông tin kết quả đầu tiên với các nguồn phát đó. /timnhac cũng dùng YouTube Music cùng Apple Music và Deezer. Không cần cookie hay khóa API. Cecilia không lấy âm thanh từ YouTube Music.

Thử bằng lệnh /play với “New Math by Tom Lehrer”. Chạy kiểm tra bằng node test_yt.cjs --live trong thư mục Discord.

## Cú pháp nhạc từ bản Python
- /play nhận tên hoặc link. Sau khi kiểm tra nguồn phát có sẵn, Cecilia thử tìm thông tin bài hát trên SoundCloud nếu có SOUNDCLOUD_ACCESS_TOKEN trong môi trường chạy bot, rồi đến YouTube Music. Có thể dùng tiền tố sc: hoặc yt: để chọn dịch vụ tra cứu.
- Với link Spotify, SoundCloud và YouTube, Cecilia dùng tên bài và nghệ sĩ để tìm bản khớp trong thư viện, tệp người dùng đã gửi hoặc kho công cộng. Bot không trích luồng âm thanh từ các dịch vụ này.
- /clear xóa hàng đợi. /stop dừng nhạc và hủy hẹn giờ. Không tìm thấy bài sẽ giữ nguyên hàng đợi, chế độ lặp và hẹn giờ.
- Kiểm tra bằng node test_legacy.cjs. Thêm --live để thử tra thông tin MISERY HARDTEKK với kênh mô phỏng.

## Voice Python trên Windows

Sau khi chạy Setup.cmd, mở Cecilia-Studio.cmd và chọn Discord. Nhập Bot Token trong cửa sổ ứng dụng. Đợi dòng “Voice Python đã kết nối Discord”. Phiên này dùng Node.js cho lệnh, chat và MyDay, cùng một tiến trình Python riêng đăng nhập Discord để phát nhạc bằng Pycord. Python tự tắt nghe và không chào khi vào voice. Tệp trong thư viện dùng FFmpeg nếu đã cài, nếu không dùng PyAV. Khi YouTube Music không trả kết quả, yt-dlp chỉ tra tên bài và nghệ sĩ từ danh sách kết quả YouTube. Đóng hẳn ứng dụng từ khay hệ thống để dừng cả hai tiến trình.

Vào kênh thoại mà bot có quyền Connect và Speak. Chọn /play rồi nhập tên bài hoặc link vào ô query duy nhất. Trong DM có thể nhắn /play kèm tên bài hoặc gửi tệp kèm lời nhắn “phát nhạc”. Tìm được tên bài trên dịch vụ nhạc chưa đảm bảo có âm thanh để phát. Dùng /queue, /skip, /clear, /pause, /resume, /stop hoặc /leave. /loop hỗ trợ một bài, cả hàng đợi hoặc tắt. /timer nhận 1–720 phút, đặt 0 để hủy. Khi hết giờ, bot dừng và xóa hàng đợi. Hàng đợi chỉ tồn tại trong phiên.

Kiểm tra cục bộ trong Discord/ bằng `.venv\Scripts\python.exe test_classic.py` và `node test_classic.cjs`. Các bài kiểm tra này không gửi âm thanh đến Discord.

### Phát từ liên kết âm thanh

Trong voice, chọn /play và dán một liên kết HTTP(S) công khai đến tệp âm thanh bạn được phép phát. Cecilia đọc dần MP3, Ogg/Opus, WAV và FLAC qua bộ giải mã FFmpeg của PyAV. M4A/MP4 cần đệm toàn bộ trong RAM để đọc chỉ mục. Giới hạn mỗi tệp từ link là 32 MiB và tối đa 20 phút phát. Liên kết cần còn hiệu lực khi bài tới lượt hoặc được lặp lại. Hàng đợi, chế độ lặp và hẹn giờ được giữ trong phiên. Link trang nghe nhạc chỉ giúp tìm tên bài để đối chiếu với thư viện hoặc kho mở.
