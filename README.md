# Cecilia AI bot discord

Bot Discord AI nói chuyện voice, chat chữ, phát nhạc theo hàng đợi và điều khiển VTube Studio. VTube Studio được người dùng mở thủ công; sau đó dùng `/connectvts` trong server để kết nối.

## Mời Cecilia vào server

[Mời Cecilia vào Discord server](https://discord.com/oauth2/authorize?client_id=1577210663363682344&permissions=2184301568&scope=bot+applications.commands)

> Người mời cần có quyền **Manage Server (Quản lý máy chủ)** trong server muốn thêm bot.

```
mimi_core.py      lõi chung: Claude, persona, memory, nghe (Whisper), nói (edge-tts)
bot.py            bot Discord chính thức (voice + chat, chạy tự động 24/7)
vtuber_local.py   app VTuber trên máy (tài khoản phụ + camera avatar)
mimi_vtuber_app.py giao diện desktop Cecilia, kết nối VTube Studio
vtuber.py         điều khiển VTube Studio (đổi model, biểu cảm)
persona.txt       tính cách | memory.json  trí nhớ | config.json  cài đặt
```

## Cài đặt (Windows và Mac)
1. Cài Python 3.10+ và Ollama cho Mac từ https://ollama.com/download/mac.
2. Mở Ollama, rồi tải model bằng `ollama pull qwen3.5:9b`.
3. Tạo môi trường Python rồi cài thư viện: `python3 -m venv .venv` và `.venv/bin/pip install -r requirements.txt`.
4. Chép `.env.example` thành `.env`, rồi điền `DISCORD_TOKEN`. Cecilia dùng model cục bộ qua Ollama, không cần API key AI.
5. Trên Mac, cài MacPorts từ https://www.macports.org/install.php rồi chạy `sudo port install ffmpeg libopus` để bật voice.
6. Tạo bot ở https://discord.com/developers/applications, mời vào server với quyền
   Connect, Speak, Use Slash Commands (scope `bot` + `applications.commands`).

## Các lệnh trong server

`/help` liệt kê lệnh ngay trong Discord.

- Voice/chat: `/join`, `/leave`, `/chat`.
- Nhạc: `/play <tên hoặc link>`, `/queue`, `/skip`, `/clearqueue`, `/stopmusic`.
- Cài đặt/trí nhớ: `/config`, `/remember`, `/memory`, `/forget`.
- Khác: `/sound <id>`, `/connectvts`, `/invitebot`.

`/chat` chỉ có trong server. Câu hỏi và câu trả lời sẽ hiện trong kênh đang dùng lệnh. Trong DM, cứ nhắn tin bình thường, không cần lệnh hay gọi tên bot. Sau `/join`, Cecilia gom lời nói thành một lượt và thường trả lời sau khoảng 2 giây im lặng hoặc khi nghe đủ khoảng ba câu. Khi trả lời voice, từng câu hiện trong kênh chat rồi Cecilia phát giọng câu đó.

Nếu bot cần điều khiển avatar từ Discord, mở VTube Studio và bật Settings → Start API, sau đó chủ bot chạy `/connectvts` và bấm **Allow** trong VTube Studio. Lần đổi tên plugin từ Mimi sang Cecilia có thể cần cấp token lại.

Muốn chat riêng, mở DM của bot rồi gửi tin nhắn bình thường; không cần `/chat` hoặc gọi tên bot. DM tách ngữ cảnh theo từng người dùng. Nếu Discord chặn DM, bật tin nhắn riêng cho thành viên server trong Privacy Settings.

Để thêm bot vào server khác, dùng `/invitebot` để lấy liên kết cài đặt OAuth của bot. Chọn server và xác nhận bằng tài khoản có quyền Manage Server. Link mời thành viên kiểu `discord.gg/...` không thể tự thêm bot vào server; ứng dụng cũng phải được cho phép cài vào server trong Developer Portal.

`/play` thêm bài vào queue từ tìm kiếm SoundCloud (ưu tiên) hoặc YouTube, hay link SoundCloud/YouTube. Có thể dùng `/play sc: tên bài` hoặc `/play yt: tên bài` để chọn nguồn. Link Spotify từng bài sẽ lấy tên qua Spotify oEmbed rồi tìm bản phát trên SoundCloud, sau đó thử YouTube; Cecilia không phát trực tiếp từ Spotify. Album và playlist Spotify chưa hỗ trợ. Dùng `/queue` để xem, `/skip` để chuyển bài, `/clearqueue` để xoá bài đang chờ, `/stopmusic` để dừng nhạc và xoá queue. yt-dlp tự chọn JavaScript runtime khả dụng để xử lý YouTube.

Trên Mac, mở **Cài đặt hệ thống > Quyền riêng tư & Bảo mật > Bản ghi âm thanh hệ thống & màn hình**. Bật `Python.app` tại `/Library/Frameworks/Python.framework/Versions/3.14/Resources/Python.app` khi chạy bot bằng Python; bật `Terminal` nếu mở bot từ Terminal. Sau khi đổi quyền, thoát hẳn rồi chạy lại bot. Khi tài khoản đã dùng `/join` bắt đầu share, bot chụp màn hình chính của máy đang chạy bot; ảnh được gửi đến Ollama cục bộ để phân tích và không lưu thành file. Bot chưa nhận trực tiếp khung hình video Discord.

Lệnh `/config` (chủ bot):
- `/config xem` xem lời chào, xưng hô và phong cách.
- `/config chao` đổi câu Cecilia nói khi vào call.
- `/config xungho` đổi cách Cecilia xưng/gọi người nghe, ví dụ “Cecilia xưng em, gọi người nghe là anh”.
- `/config phongcach` đổi phong cách trả lời.
- `/config macdinh` đặt lại cấu hình mặc định.
Bot không phát video/screenshare của chính nó lên Discord. Cecilia chỉ đọc màn hình chính của Mac đang chạy bot khi bạn bật stream; bot không nhận trực tiếp khung hình video Discord.

## App VTuber
Bạn tự đăng nhập Discord bằng tài khoản phụ (một lần). App không dùng token tài khoản.

Mở `Cecilia VTuber.app` để chạy giao diện desktop, hoặc chạy `python mimi_vtuber_app.py`. Cecilia dùng model trong `config.json` và điều khiển VTube Studio; Discord không cần chạy. Bật **Cho phép xem màn hình chính khi trả lời** để chụp màn hình một lần khi Cecilia xử lý mỗi câu hỏi; cần Ollama với model hỗ trợ ảnh. Nếu không chụp được, bật quyền màn hình cho `Cecilia VTuber` hoặc Python.app/Terminal trong Cài đặt hệ thống rồi khởi động lại app. Chọn tai nghe/loa làm đầu ra để nghe trả lời. Chọn BlackHole/Dubbing Virtual Device làm đầu ra nếu muốn gửi tiếng Cecilia vào VTube Studio. Giao diện cũng cho phép chat bằng chữ và chỉnh lời chào/xưng hô/phong cách. Cấu hình dùng chung với bot Discord.

Cáp âm thanh ảo (2 cái):
- Windows: VB-Cable + VB-Cable A+B (mặc định: nghe `CABLE-A Output`, nói vào `CABLE-B Input`)
- Mac: BlackHole 2ch + 16ch (mặc định: nghe `BlackHole 16ch`, nói vào `BlackHole 2ch`)
- Tên khác trên máy bạn: `python vtuber_local.py --devices`, rồi thêm `audio_in` / `audio_out` vào `config.json`.

Nối dây:
1. Discord (tài khoản phụ): đầu ra = cáp "vào" của app (Windows `CABLE-A Input`, Mac `BlackHole 16ch`);
   mic = cáp "ra" của app (Windows `CABLE-B Output`, Mac `BlackHole 2ch`); camera = `OBS Virtual Camera`.
2. VTube Studio: bật API (Settings > Start API), micro = cáp "ra" để nhép miệng. Trong giao diện, bấm **Kết nối VTube Studio**; lần đầu sẽ có popup xin quyền, bấm Allow.
3. OBS: thêm nguồn lấy hình VTube Studio, bấm Start Virtual Camera.
4. Share màn hình thì bạn bấm tay trên tài khoản phụ.

## Đổi model VTuber
```
python vtuber_local.py --models          # xem danh sách model trong VTube Studio
python vtuber_local.py --model "TênModel"  # đổi và nhớ cho lần sau
```
Hoặc sửa `vtuber_model` trong `config.json`.

## Biểu cảm
Cecilia gắn một thẻ cảm xúc cho mỗi câu: vui, ngại, giận, buồn, bất ngờ, bình thường.
Trong VTube Studio, **đặt tên expression (hoặc hotkey) trùng cảm xúc**, tiếng Việt hay tiếng Anh đều được:
`vui/happy`, `ngại/shy`, `giận/angry`, `buồn/sad`, `bất ngờ/surprised`. Cecilia bật biểu cảm khi nói và tắt khi nói xong.
Ưu tiên dùng expression (file .exp3.json) vì Cecilia tắt lại được chính xác.

## Song ngữ Việt và Anh
Người đối diện nói tiếng nào thì Cecilia nghe và trả lời bằng tiếng đó. Giọng tự đổi theo ngôn ngữ của câu trả lời
(`tts_voice_vi`, `tts_voice_en`). Muốn cố định ngôn ngữ nghe: `"stt_language": "vi"` hoặc `"en"`.

## Trí nhớ tự động
Sau mỗi lượt nói chuyện, Cecilia tự lọc ra điều đáng nhớ lâu dài (tên, sở thích, dự định...) và lưu vào `memory.json`.
Không lưu thông tin nhạy cảm (sức khoẻ, tiền bạc, mật khẩu, địa chỉ...). Quá 80 mục thì tự gộp bớt.
- Xem: `/memory` (Discord) hoặc `python vtuber_local.py --memory`
- Xoá: `/forget từkhoá` hoặc `python vtuber_local.py --forget từkhoá`
- Tắt hẳn: `"auto_memory": false` trong `config.json`
- Trong server Discord, nhớ báo mọi người là Cecilia có ghi nhớ những gì họ nói.

## Giọng dễ thương
1. **Không cần cài gì:** chỉnh `tts_pitch` (vd `+20Hz`), `tts_rate`, hoặc đổi giọng edge
   (`edge-tts --list-voices`, tiếng Anh thử `en-US-AnaNeural`, `en-US-JennyNeural`).
2. **GPT-SoVITS (tiếng Anh, giọng tìm trên mạng):** chạy `api_v2.py` của GPT-SoVITS, rồi trong `config.json` đặt
   `"tts_provider": "gpt-sovits"`, `"sovits_ref_audio"` (file giọng mẫu 3-10 giây, đường dẫn trên máy chạy server),
   `"sovits_prompt_text"` (lời nói trong file mẫu). Tiếng Việt vẫn dùng giọng edge vì mình không chắc GPT-SoVITS đọc được tiếng Việt.
3. **RVC (cả Việt lẫn Anh, chỉ cho app VTuber):** chạy một voice changer RVC thời gian thực giữa app và Discord:
   `audio_out` = cáp đi vào voice changer, đầu ra voice changer = mic của Discord. Giọng Cecilia sẽ được đổi sang giọng RVC bạn chọn.
Lưu ý: chỉ dùng model giọng có giấy phép cho phép, và không dùng giọng người thật khi chưa được họ đồng ý.

## "Train" Cecilia
- Tính cách: sửa `persona.txt`.
- Trí nhớ: Cecilia tự ghi nhớ; có thể dạy thêm bằng `/remember` hoặc sửa `memory.json`. Bot và app đọc chung một file.
- Model Claude và giọng: xem `config.json` (`model`, `tts_voice_vi`, `tts_voice_en`...).

## Chạy bot trên Mac

Mở `Cecilia Bot.command` để chạy bot liên tục; đóng cửa sổ Terminal để dừng. Mỗi lần mở file, launcher ngăn chạy trùng bot. Log hoạt động và hội thoại sẽ hiện trong cửa sổ Terminal, không ghi thành file log riêng.

VTube Studio mở thủ công. Khi app đã mở và bật Settings → Start API, chạy `/connectvts` trong server và bấm **Allow** nếu VTube Studio hỏi quyền.

## Windows

[Cecilia Studio](windows/README.md) includes chat, local screen analysis, MyDay, Discord, hands-free voice and VTube Studio.
