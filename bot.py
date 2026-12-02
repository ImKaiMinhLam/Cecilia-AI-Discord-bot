"""Bot Discord Cecilia (voice, chat riêng và chat server), dùng chung lõi với app VTuber."""
import asyncio
import io
import os
import re
import shlex
import shutil
import urllib.parse
import tempfile
import uuid
from collections import deque

import certifi
os.environ.setdefault("SSL_CERT_FILE", certifi.where())

import discord
import httpx

import mimi_core as core
from vtuber import VTuber

MACPORTS_FFMPEG = "/opt/local/bin/ffmpeg"
MACPORTS_OPUS = "/opt/local/lib/libopus.dylib"
if not discord.opus.is_loaded() and os.path.isfile(MACPORTS_OPUS):
    discord.opus.load_opus(MACPORTS_OPUS)

LISTEN_SECONDS = 2
VOICE_IDLE_SECONDS = 2.2
intents = discord.Intents.default()
intents.voice_states = True
intents.dm_messages = True
bot = discord.Bot(intents=intents)
listening: dict[int, bool] = {}
listen_tasks: dict[int, asyncio.Task] = {}
speech_locks: dict[int, asyncio.Lock] = {}
reply_locks: dict[int, asyncio.Lock] = {}
pending_voice: dict[tuple[int, int], dict] = {}
share_owner_ids: dict[int, int] = {}
share_text_channels: dict[int, discord.abc.Messageable] = {}
share_active: dict[int, bool] = {}
share_tasks: dict[int, asyncio.Task] = {}
latest_share_frames: dict[int, bytes] = {}
share_capture_warned: set[int] = set()
music_tokens: dict[int, str] = {}
music_queues: dict[int, deque[dict[str, str]]] = {}
music_current: dict[int, dict[str, str]] = {}
music_channels: dict[int, discord.abc.Messageable] = {}
vtuber = VTuber()
vtuber_start_task: asyncio.Task | None = None


async def speak(vc: discord.VoiceClient, text: str):
    guild_id = vc.channel.guild.id
    lock = speech_locks.setdefault(guild_id, asyncio.Lock())
    async with lock:
        path = await core.synth(text)
        executable = MACPORTS_FFMPEG if os.path.isfile(MACPORTS_FFMPEG) else "ffmpeg"
        loop = asyncio.get_running_loop()
        finished = loop.create_future()

        def after(error):
            def complete():
                try:
                    os.remove(path)
                except OSError:
                    pass
                if finished.done():
                    return
                if error:
                    finished.set_exception(error)
                else:
                    finished.set_result(None)

            loop.call_soon_threadsafe(complete)

        try:
            vc.play(discord.FFmpegPCMAudio(path, executable=executable), after=after)
            await finished
        except BaseException:
            try:
                os.remove(path)
            except OSError:
                pass
            raise


async def speak_reply(vc: discord.VoiceClient, text: str, channel=None, emotion="bình thường"):
    """Show each sentence in chat as Cecilia speaks it; animate the connected VTS model."""
    parts = core.speech_chunks(text) or [text.strip()]
    guild_id = vc.channel.guild.id
    lock = reply_locks.setdefault(guild_id, asyncio.Lock())
    async with lock:
        try:
            await vtuber.emote(emotion)
            for part in parts:
                if not part:
                    continue
                if channel:
                    try:
                        await channel.send(
                            f"**Cecilia:** {part}",
                            allowed_mentions=discord.AllowedMentions.none(),
                        )
                    except discord.HTTPException as exc:
                        print(f"Không hiện được phụ đề voice: {exc}")
                await speak(vc, part)
        finally:
            await vtuber.reset()


async def show_reply(channel, text: str):
    """Display a text-only reply in sentence-sized chunks."""
    for part in core.speech_chunks(text) or [text.strip()]:
        if part:
            await channel.send(part, allowed_mentions=discord.AllowedMentions.none())


def _safe_music_error(value: object) -> str:
    """Keep temporary signed media URLs out of Terminal logs and Discord errors."""
    return re.sub(r"https?://[^\s]+", "[URL ẩn]", str(value))


def resolve_music_stream(query: str) -> tuple[str, str, dict[str, str], str]:
    """Resolve a supported link or search to a playable stream, preferring SoundCloud."""
    from yt_dlp import YoutubeDL

    query = query.strip()
    if not query:
        raise ValueError("Nhập link hoặc tên bài hát.")
    parsed = urllib.parse.urlsplit(query)
    search_query = query
    targets: list[tuple[str, str]]
    lower_query = query.lower()
    if lower_query.startswith(("sc:", "soundcloud:")):
        search_query = query.split(":", 1)[1].strip()
        if not search_query:
            raise ValueError("Sau `sc:` hãy nhập tên bài muốn tìm trên SoundCloud.")
        targets = [("SoundCloud", f"scsearch1:{search_query}")]
    elif lower_query.startswith(("yt:", "youtube:")):
        search_query = query.split(":", 1)[1].strip()
        if not search_query:
            raise ValueError("Sau `yt:` hãy nhập tên bài muốn tìm trên YouTube.")
        targets = [("YouTube", f"ytsearch1:{search_query}")]
    elif parsed.scheme:
        if parsed.scheme.lower() not in {"http", "https"}:
            raise ValueError("Chỉ nhận link http/https hoặc tên bài hát.")
        host = (parsed.hostname or "").lower().rstrip(".")
        if host == "open.spotify.com" or host == "spotify.link":
            spotify_url = query
            if host == "spotify.link":
                short_link = httpx.get(query, timeout=12, follow_redirects=True)
                short_link.raise_for_status()
                spotify_url = str(short_link.url)
            spotify_parsed = urllib.parse.urlsplit(spotify_url)
            spotify_parts = [part for part in spotify_parsed.path.split("/") if part]
            spotify_parts = [part for part in spotify_parts if not part.startswith("intl-")]
            if spotify_parsed.hostname != "open.spotify.com" or not spotify_parts or spotify_parts[0] != "track":
                raise ValueError("Hiện Spotify hỗ trợ link từng bài hát; link album/playlist chưa hỗ trợ.")
            response = httpx.get(
                "https://open.spotify.com/oembed",
                params={"url": spotify_url},
                timeout=12,
                follow_redirects=True,
            )
            response.raise_for_status()
            search_query = (response.json().get("title") or "").strip()
            if not search_query:
                raise RuntimeError("Spotify không trả về tên bài hát để tìm nguồn phát.")
            targets = [
                ("SoundCloud", f"scsearch1:{search_query}"),
                ("YouTube", f"ytsearch1:{search_query}"),
            ]
        elif host == "soundcloud.com" or host.endswith(".soundcloud.com"):
            targets = [("SoundCloud", query)]
        elif host == "youtube.com" or host.endswith(".youtube.com") or host == "youtu.be":
            targets = [("YouTube", query)]
        else:
            raise ValueError("Link hỗ trợ YouTube, SoundCloud hoặc Spotify (một bài hát).")
    else:
        targets = [
            ("SoundCloud", f"scsearch1:{search_query}"),
            ("YouTube", f"ytsearch1:{search_query}"),
        ]

    options = {
        "format": "bestaudio/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "cachedir": False,
        "socket_timeout": 15,
        "extractor_retries": 2,
    }
    failures = []
    for source_name, target in targets:
        try:
            with YoutubeDL(options) as ydl:
                info = ydl.extract_info(target, download=False)
            if info and info.get("entries") is not None:
                info = next((entry for entry in info["entries"] if entry), None)
            if not info or not info.get("url"):
                raise RuntimeError("không tìm thấy luồng âm thanh")
            allowed_headers = {"user-agent", "accept", "accept-language", "referer", "origin"}
            headers = {
                str(name): str(value).replace("\r", " ").replace("\n", " ")
                for name, value in (info.get("http_headers") or {}).items()
                if str(name).lower() in allowed_headers
            }
            if not any(name.lower() == "referer" for name in headers):
                fallback_referer = (
                    "https://soundcloud.com/" if source_name == "SoundCloud" else "https://www.youtube.com/"
                )
                headers["Referer"] = info.get("webpage_url") or fallback_referer
            return info["url"], info.get("title") or search_query, headers, source_name
        except Exception as exc:
            failures.append(f"{source_name}: {_safe_music_error(exc)[:180]}")
    raise RuntimeError("Không tìm được nguồn phát. " + " | ".join(failures))


async def play_next_music(guild_id: int, vc: discord.VoiceClient, *, announce: bool = True):
    """Start the next queued item, resolving its stream only when it is about to play."""
    if guild_id in music_tokens:
        return music_current.get(guild_id)
    queue = music_queues.setdefault(guild_id, deque())
    channel = music_channels.get(guild_id)
    executable = MACPORTS_FFMPEG if os.path.isfile(MACPORTS_FFMPEG) else "ffmpeg"
    loop = asyncio.get_running_loop()

    while queue and vc and vc.is_connected():
        track = queue.popleft()
        try:
            print(
                f"[music][{guild_id}] resolving queued query={track['query'][:180]!r}",
                flush=True,
            )
            stream_url, title, headers, source_name = await asyncio.to_thread(
                resolve_music_stream, track["query"]
            )
            track["title"] = title
            track["source"] = source_name
            header_block = "".join(f"{name}: {value}\r\n" for name, value in headers.items())
            ffmpeg_stderr = io.BytesIO()
            ffmpeg_audio = discord.FFmpegPCMAudio(
                stream_url,
                executable=executable,
                stderr=ffmpeg_stderr,
                before_options=(
                    "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 "
                    f"-headers {shlex.quote(header_block)}"
                ),
                options="-vn",
            )
            source = discord.PCMVolumeTransformer(
                ffmpeg_audio,
                volume=0.35,
            )
        except Exception as exc:
            print(
                f"[music][{guild_id}] resolve/start-source failed "
                f"query={track['query'][:180]!r}: {type(exc).__name__}: "
                f"{_safe_music_error(exc)[:500]}",
                flush=True,
            )
            if channel:
                try:
                    await channel.send(
                        f"Bỏ qua bài **{track.get('title', track['query'])[:150]}** "
                        f"vì không mở được ({type(exc).__name__})."
                    )
                except discord.HTTPException:
                    pass
            continue

        token = uuid.uuid4().hex
        music_tokens[guild_id] = token
        music_current[guild_id] = track

        def after(error):
            def finish():
                if music_tokens.get(guild_id) != token:
                    return
                music_tokens.pop(guild_id, None)
                music_current.pop(guild_id, None)
                process = getattr(ffmpeg_audio, "_process", None)
                return_code = process.poll() if process else None
                ffmpeg_error = ffmpeg_stderr.getvalue().decode("utf-8", "replace").strip()
                failed = error is not None or return_code not in (None, 0)
                if failed:
                    diagnostic = _safe_music_error(ffmpeg_error or error or "unknown FFmpeg error")
                    print(
                        f"[music][{guild_id}] playback failed source={source_name} "
                        f"exit={return_code} title={track.get('title', track['query'])[:180]!r}: "
                        f"{diagnostic[-500:]}",
                        flush=True,
                    )
                    if channel:
                        asyncio.create_task(channel.send(
                            f"Cecilia không phát được bài từ {source_name}; đang chuyển sang bài kế tiếp."
                        ))
                else:
                    print(
                        f"[music][{guild_id}] finished source={source_name} "
                        f"{track.get('title', track['query'])[:180]!r}",
                        flush=True,
                    )
                asyncio.create_task(play_next_music(guild_id, vc, announce=True))

            loop.call_soon_threadsafe(finish)

        try:
            vc.play(source, after=after, signal_type="music")
        except Exception as exc:
            print(
                f"[music][{guild_id}] voice_client.play failed for {title[:180]!r}: "
                f"{type(exc).__name__}: {str(exc)[:500]}",
                flush=True,
            )
            music_tokens.pop(guild_id, None)
            music_current.pop(guild_id, None)
            if channel:
                try:
                    await channel.send(f"Không phát được bài ({type(exc).__name__}); đang thử bài kế tiếp.")
                except discord.HTTPException:
                    pass
            continue

        print(f"[music][{guild_id}] started source={source_name} {title[:180]!r}", flush=True)
        if announce and channel:
            try:
                await channel.send(f"Đang phát **{title[:180]}** từ {source_name}.")
            except discord.HTTPException:
                pass
        return track

    music_queues.pop(guild_id, None)
    music_current.pop(guild_id, None)
    music_channels.pop(guild_id, None)
    return None


async def watch_share(guild_id: int, vc: discord.VoiceClient):
    described = False
    while share_active.get(guild_id) and vc.is_connected():
        try:
            frame = await asyncio.to_thread(core.capture_primary_display)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"Không xem được màn hình share: {type(e).__name__}: {e}")
            if guild_id not in share_capture_warned:
                share_capture_warned.add(guild_id)
                channel = share_text_channels.get(guild_id)
                if channel:
                    try:
                        await channel.send(
                            "Cecilia chưa chụp được màn hình. Mở Cài đặt hệ thống > Quyền riêng tư & Bảo mật > "
                            "Bản ghi âm thanh hệ thống & màn hình. Bật Python.app tại "
                            "/Library/Frameworks/Python.framework/Versions/3.14/Resources/Python.app "
                            "(hoặc Terminal nếu chạy bot từ Terminal), rồi thoát hẳn và mở lại bot. "
                            "Quyền này cần cấp cho tiến trình đang chạy bot."
                        )
                    except discord.HTTPException:
                        pass
        else:
            latest_share_frames[guild_id] = frame
            share_capture_warned.discard(guild_id)
            if not described:
                channel = share_text_channels.get(guild_id)
                try:
                    emotion, description = await core.describe_image(frame)
                    if description and vc.is_connected() and not vc.is_playing():
                        await speak_reply(vc, description, channel, emotion)
                except Exception as e:
                    print(f"Đã chụp màn hình nhưng Cecilia không phân tích được ảnh: {type(e).__name__}: {e}")
                    if channel:
                        await channel.send(
                            "Cecilia đã chụp được màn hình nhưng chưa phân tích được ảnh. "
                            "Kiểm tra Ollama và chọn model có vision trong config.json."
                        )
                if channel:
                    await channel.send(
                        "Cecilia đọc màn hình chính của máy chạy bot khi bạn bật share. "
                        "Bot chưa nhận trực tiếp khung hình video Discord; nội dung muốn Cecilia xem "
                        "phải đang hiện trên màn hình máy chạy bot."
                    )
                described = True
        await asyncio.sleep(2)


def begin_share_watch(guild_id: int, vc: discord.VoiceClient):
    task = share_tasks.get(guild_id)
    if task and not task.done():
        return
    share_active[guild_id] = True
    share_tasks[guild_id] = asyncio.create_task(watch_share(guild_id, vc))


def end_share_watch(guild_id: int):
    share_active[guild_id] = False
    latest_share_frames.pop(guild_id, None)
    share_capture_warned.discard(guild_id)
    task = share_tasks.pop(guild_id, None)
    if task and not task.done():
        task.cancel()


def _sentence_count(text: str) -> int:
    return len([s for s in core.speech_chunks(text) if s])


async def _flush_voice_turn(key: tuple[int, int]):
    try:
        await asyncio.sleep(VOICE_IDLE_SECONDS)
        await _answer_voice_turn(key)
    except asyncio.CancelledError:
        pass


async def _answer_voice_turn(key: tuple[int, int]):
    state = pending_voice.pop(key, None)
    if not state:
        return
    task = state.get("flush_task")
    if task and task is not asyncio.current_task() and not task.done():
        task.cancel()
    guild = state["guild"]
    vc = guild.voice_client
    if not listening.get(guild.id) or not vc or not vc.is_connected() or guild.id in music_tokens:
        return
    transcript = " ".join(state["parts"]).strip()
    text = core.addressed_message(transcript)
    if not text:
        return
    try:
        lock = reply_locks.setdefault(guild.id, asyncio.Lock())
        async with lock:
            emotion, reply = await core.think(
                text,
                speaker=state["name"],
                image=latest_share_frames.get(guild.id),
            )
        print(f"[chat][voice:{guild.id}][{state['name']}] {text}", flush=True)
        print(f"[chat][Cecilia][voice:{guild.id}] {reply}", flush=True)
        await speak_reply(vc, reply, share_text_channels.get(guild.id), emotion)
    except Exception as exc:
        print(f"Cecilia chưa trả lời được trong voice: {type(exc).__name__}: {exc}")


async def on_audio(sink: discord.sinks.WaveSink, vc: discord.VoiceClient, guild):
    for user_id, audio in sink.audio_data.items():
        if vc.is_playing() or guild.id in music_tokens:
            return
        member = guild.get_member(user_id)
        if member and member.bot:
            continue
        name = member.display_name if member else "ai đó"
        path = None
        try:
            audio_bytes = audio.file.getvalue()
            if not audio_bytes:
                continue
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                f.write(audio_bytes)
                path = f.name
            text = await asyncio.to_thread(core.transcribe, path)
            if len(text) < 3:
                continue
            print(f"[{name}] {text}")
            key = (guild.id, user_id)
            state = pending_voice.setdefault(
                key, {"guild": guild, "name": name, "parts": [], "segments": 0, "flush_task": None}
            )
            state["name"] = name
            state["parts"].append(text.strip())
            state["segments"] += 1
            previous = state.get("flush_task")
            if previous and not previous.done():
                previous.cancel()
            merged = " ".join(state["parts"])
            if _sentence_count(merged) >= 3 or state["segments"] >= 4 or len(merged) >= 420:
                await _answer_voice_turn(key)
            else:
                state["flush_task"] = asyncio.create_task(_flush_voice_turn(key))
            return  # mỗi lượt chỉ trả lời 1 người
        except Exception as e:
            print(f"Lỗi nghe/trả lời trong voice ({name}): {type(e).__name__}: {e}")
        finally:
            if path:
                try:
                    os.remove(path)
                except OSError:
                    pass


async def listen_loop(vc: discord.VoiceClient, guild):
    while listening.get(guild.id) and vc.is_connected():
        done = asyncio.Event()

        async def callback(sink, *_):
            try:
                await on_audio(sink, vc, guild)
            except Exception as e:
                print(f"Lỗi xử lý voice callback: {type(e).__name__}: {e}")
            finally:
                done.set()

        try:
            vc.start_recording(discord.sinks.WaveSink(), callback)
        except Exception as e:
            print(f"Không khởi động được nghe voice: {type(e).__name__}: {e}")
            await asyncio.sleep(2)
            continue

        await asyncio.sleep(LISTEN_SECONDS)
        try:
            if vc.is_recording():
                vc.stop_recording()
        except Exception as e:
            print(f"Không dừng được lượt ghi voice: {type(e).__name__}: {e}")
        try:
            await asyncio.wait_for(done.wait(), timeout=180)
        except asyncio.TimeoutError:
            print("Voice callback quá lâu; Cecilia sẽ tiếp tục lắng nghe.")


@bot.slash_command(
    description="Cecilia vào voice call của bạn",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def join(ctx: discord.ApplicationContext):
    if not ctx.author.voice:
        return await ctx.respond("Bạn phải vào voice channel trước đã!")
    await ctx.defer(ephemeral=False)
    channel = ctx.author.voice.channel
    vc = ctx.guild.voice_client
    try:
        if vc and vc.is_connected():
            if vc.channel.id != channel.id:
                await vc.move_to(channel)
        else:
            # Pycord's Connectable.connect() no longer exposes self_deaf;
            # VoiceClient defaults to self_deaf=False, which allows reception.
            vc = await channel.connect()
    except Exception as e:
        print(f"Không vào được voice channel: {type(e).__name__}: {e}")
        return await ctx.followup.send(
            f"Cecilia chưa vào được voice ({type(e).__name__}). "
            f"Chi tiết: {str(e)[:250] or 'không có thêm thông tin'}. "
            "Kiểm tra quyền Connect/Speak của bot rồi thử lại nhé."
        )

    listening[ctx.guild.id] = True
    share_owner_ids[ctx.guild.id] = ctx.author.id
    share_text_channels[ctx.guild.id] = ctx.channel
    print(f"[activity][{ctx.guild.id}] {ctx.author.display_name} joined voice {channel.name}", flush=True)
    await ctx.followup.send("Cecilia đến rồi nè!")
    task = listen_tasks.get(ctx.guild.id)
    try:
        if not task or task.done():
            await speak(vc, core.load_config().get("join_greeting", "Chào mọi người, Cecilia đến rồi nè!"))
            listen_tasks[ctx.guild.id] = asyncio.create_task(listen_loop(vc, ctx.guild))
    except Exception as e:
        print(f"Lỗi phát giọng chào: {type(e).__name__}: {e}")
        await ctx.followup.send("Cecilia đã vào call nhưng chưa phát được giọng; Cecilia vẫn sẽ thử lắng nghe.")
        if not task or task.done():
            listen_tasks[ctx.guild.id] = asyncio.create_task(listen_loop(vc, ctx.guild))
    if getattr(ctx.author.voice, "self_stream", False):
        begin_share_watch(ctx.guild.id, vc)


@bot.event
async def on_voice_state_update(member, before, after):
    guild_id = member.guild.id
    if member.id != share_owner_ids.get(guild_id):
        return
    vc = member.guild.voice_client
    if getattr(after, "self_stream", False) and vc and vc.is_connected():
        begin_share_watch(guild_id, vc)
    elif getattr(before, "self_stream", False):
        end_share_watch(guild_id)


config_group = bot.create_group(
    "config",
    "Xem và chỉnh cách Cecilia hoạt động",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)


async def require_bot_owner(ctx: discord.ApplicationContext) -> bool:
    if await bot.is_owner(ctx.author):
        return True
    await ctx.respond("Chỉ chủ bot mới được chỉnh cấu hình chung của Cecilia.", ephemeral=True)
    return False


@config_group.command(name="xem", description="Xem lời chào và cách xưng hô hiện tại")
async def config_show(ctx: discord.ApplicationContext):
    if not await require_bot_owner(ctx):
        return
    cfg = core.load_config()
    greeting = cfg.get("join_greeting", "Chào mọi người, Cecilia đến rồi nè!")
    address = cfg.get("address_style", "Cecilia xưng là Cecilia, gọi người đang nói là bạn.")
    style = cfg.get("response_style", "") or "Mặc định trong persona.txt"
    await ctx.respond(
        f"**Lời chào khi vào call:** {greeting}\n"
        f"**Xưng hô:** {address}\n"
        f"**Phong cách:** {style}",
        ephemeral=True,
    )


@config_group.command(name="chao", description="Đổi câu Cecilia nói khi vào call")
async def config_greeting(
    ctx: discord.ApplicationContext,
    loi_chao: discord.Option(str, "Câu chào Cecilia sẽ nói khi vào call", max_length=300),
):
    if not await require_bot_owner(ctx):
        return
    greeting = loi_chao.strip()
    if not greeting:
        return await ctx.respond("Lời chào không được để trống.", ephemeral=True)
    core.save_config(join_greeting=greeting)
    await ctx.respond(f"Đã lưu lời chào: {greeting}", ephemeral=True)


@config_group.command(name="xungho", description="Đặt cách Cecilia xưng và gọi người nghe")
async def config_address(
    ctx: discord.ApplicationContext,
    quy_tac: discord.Option(str, "Ví dụ: Cecilia xưng em, gọi người nghe là anh", max_length=200),
):
    if not await require_bot_owner(ctx):
        return
    address = quy_tac.strip()
    if not address:
        return await ctx.respond("Cách xưng hô không được để trống.", ephemeral=True)
    core.save_config(address_style=address)
    await ctx.respond(f"Đã lưu cách xưng hô: {address}", ephemeral=True)


@config_group.command(name="phongcach", description="Đặt phong cách trả lời của Cecilia")
async def config_style(
    ctx: discord.ApplicationContext,
    mo_ta: discord.Option(str, "Ví dụ: vui vẻ, ngắn gọn, hay pha trò", max_length=300),
):
    if not await require_bot_owner(ctx):
        return
    style = mo_ta.strip()
    if not style:
        return await ctx.respond("Phong cách không được để trống.", ephemeral=True)
    core.save_config(response_style=style)
    await ctx.respond(f"Đã lưu phong cách: {style}", ephemeral=True)


@config_group.command(name="macdinh", description="Đặt lại lời chào và xưng hô mặc định")
async def config_reset(ctx: discord.ApplicationContext):
    if not await require_bot_owner(ctx):
        return
    core.save_config(
        join_greeting="Chào mọi người, Cecilia đến rồi nè!",
        address_style="Cecilia xưng là Cecilia, gọi người đang nói là bạn.",
        response_style="",
    )
    await ctx.respond("Đã đặt lại lời chào, xưng hô và phong cách mặc định.", ephemeral=True)


@bot.slash_command(
    description="Cecilia rời voice call",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def leave(ctx: discord.ApplicationContext):
    guild_id = ctx.guild.id
    listening[ctx.guild.id] = False
    end_share_watch(ctx.guild.id)
    share_owner_ids.pop(ctx.guild.id, None)
    music_tokens.pop(guild_id, None)
    music_current.pop(guild_id, None)
    music_queues.pop(guild_id, None)
    music_channels.pop(guild_id, None)
    for key, state in list(pending_voice.items()):
        if key[0] == ctx.guild.id:
            task = state.get("flush_task")
            if task and not task.done():
                task.cancel()
            pending_voice.pop(key, None)
    if ctx.voice_client:
        if ctx.voice_client.is_playing() or ctx.voice_client.is_paused():
            ctx.voice_client.stop()
        await ctx.voice_client.disconnect()
    print(f"[activity][{guild_id}] {ctx.author.display_name} left voice", flush=True)
    await ctx.respond("Bye bye!")


@bot.slash_command(
    description="Chat chữ với Cecilia trong server",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def chat(ctx: discord.ApplicationContext, message: str):
    print(f"[chat][server:{ctx.guild.id}][{ctx.author.display_name}] {message}", flush=True)
    await ctx.defer(ephemeral=False)
    transcript = f"**{ctx.author.display_name}:** {message}"
    for start in range(0, len(transcript), 1900):
        await ctx.followup.send(
            transcript[start:start + 1900],
            allowed_mentions=discord.AllowedMentions.none(),
        )
    _, reply = await core.think(
        message,
        speaker=ctx.author.display_name,
        history_key=f"discord-server:{ctx.guild.id}:{ctx.author.id}",
    )
    print(f"[chat][Cecilia][server:{ctx.guild.id}] {reply}", flush=True)
    await show_reply(ctx.channel, reply)


@bot.event
async def on_message(message: discord.Message):
    """Reply to ordinary DM text; slash commands stay server-only."""
    if message.author.bot or message.guild is not None:
        return
    text = (message.content or "").strip()
    if not text:
        return
    try:
        print(f"[chat][DM:{message.author.id}][{message.author.display_name}] {text}", flush=True)
        async with message.channel.typing():
            _, reply = await core.think(
                text,
                speaker=message.author.display_name,
                history_key=f"discord-dm:{message.author.id}",
                private=True,
            )
        print(f"[chat][Cecilia][DM:{message.author.id}] {reply}", flush=True)
        await show_reply(message.channel, reply)
    except Exception as exc:
        print(f"Lỗi trả lời DM: {type(exc).__name__}: {exc}")
        try:
            await message.channel.send("Cecilia đang gặp lỗi khi trả lời; thử nhắn lại sau nhé.")
        except discord.HTTPException:
            pass


@bot.slash_command(
    name="help",
    description="Xem các lệnh Cecilia dùng trong server",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def help_command(ctx: discord.ApplicationContext):
    commands = (
        "**Voice và chat**\n"
        "`/join` vào voice và bắt đầu nghe · `/leave` rời voice · `/chat` chat chữ công khai trong server\n\n"
        "**Nhạc**\n"
        "`/play <tên hoặc link>` thêm bài vào queue · `/queue` xem bài đang phát và danh sách chờ\n"
        "Tìm mặc định ưu tiên SoundCloud; thêm `sc:` hoặc `yt:` để chọn nguồn. Link Spotify từng bài sẽ được tìm bản phát tương ứng.\n"
        "`/skip` chuyển bài · `/clearqueue` xoá các bài đang chờ · `/stopmusic` dừng nhạc\n\n"
        "**Cecilia**\n"
        "`/config xem|chao|xungho|phongcach|macdinh` chỉnh cách nói (chủ bot)\n"
        "`/remember <điều>` dạy Cecilia nhớ · `/memory` xem trí nhớ · `/forget <từ khoá>` xoá\n"
        "`/sound <id>` phát soundboard · `/connectvts` nối VTube Studio · `/invitebot` lấy link mời · `/help` xem trợ giúp"
    )
    await ctx.respond(commands, ephemeral=True)

@bot.slash_command(
    name="invitebot",
    description="Lấy liên kết để thêm Cecilia vào server",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def invite_bot(ctx: discord.ApplicationContext):
    app_id = bot.application_id
    if not app_id:
        return await ctx.respond("Chưa lấy được Application ID; thử lại sau khi bot online.", ephemeral=bool(ctx.guild))
    permissions = discord.Permissions(
        view_channel=True,
        send_messages=True,
        read_message_history=True,
        embed_links=True,
        attach_files=True,
        connect=True,
        speak=True,
        use_voice_activation=True,
        use_application_commands=True,
    )
    query = urllib.parse.urlencode({
        "client_id": str(app_id),
        "permissions": str(permissions.value),
        "scope": "bot applications.commands",
    })
    url = f"https://discord.com/oauth2/authorize?{query}"
    content = (
        f"Liên kết thêm Cecilia vào server: {url}\n"
        "Chọn server rồi bấm Authorize. Bạn cần quyền Manage Server; bot không thể tự vào server "
        "chỉ bằng link mời discord.gg. Nếu link báo không thể cài, kiểm tra Public Bot và cài đặt server "
        "trong Developer Portal."
    )
    await ctx.respond(content, ephemeral=bool(ctx.guild), allowed_mentions=discord.AllowedMentions.none())


@bot.slash_command(
    name="connectvts",
    description="Kết nối bot với VTube Studio và tải model đã chọn",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def connect_vts_command(ctx: discord.ApplicationContext):
    if not await bot.is_owner(ctx.author):
        return await ctx.respond("Chỉ chủ bot mới được kết nối VTube Studio trên máy chạy bot.", ephemeral=True)
    await ctx.defer(ephemeral=True)
    try:
        connected = await asyncio.wait_for(vtuber.connect(), timeout=60)
        if not connected:
            return await ctx.followup.send(
                f"VTube Studio chưa cấp quyền cho Cecilia: {vtuber.last_error}", ephemeral=True
            )
        model = core.load_config().get("vtuber_model", "").strip()
        if model and await vtuber.load_model(model):
            await ctx.followup.send(f"Đã kết nối VTube Studio và tải model **{model}**.", ephemeral=True)
        elif model:
            await ctx.followup.send(
                f"Đã kết nối, nhưng không tìm thấy model **{model}** trong VTube Studio.", ephemeral=True
            )
        else:
            await ctx.followup.send("Đã kết nối VTube Studio.", ephemeral=True)
    except asyncio.TimeoutError:
        await ctx.followup.send(
            "Hết thời gian chờ. Mở VTube Studio, bật Settings → Start API, rồi chạy /connectvts lại "
            "và bấm Allow trong cửa sổ quyền Cecilia.",
            ephemeral=True,
        )
    except Exception as exc:
        await ctx.followup.send(f"Kết nối VTube Studio lỗi: {type(exc).__name__}: {exc}", ephemeral=True)


@bot.slash_command(
    description="Dạy Cecilia nhớ một điều (dùng chung với app VTuber)",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def remember(ctx: discord.ApplicationContext, fact: str):
    core.remember(fact)
    await ctx.respond(f"Cecilia nhớ rồi: {fact}")


@bot.slash_command(
    description="Xem những điều Cecilia đã nhớ",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def memory(ctx: discord.ApplicationContext):
    items = core.facts()
    text = "\n".join(f"- {x}" for x in items[-25:]) or "Cecilia chưa nhớ gì cả."
    await ctx.respond(text[:1900], ephemeral=True)


@bot.slash_command(
    description="Bảo Cecilia quên những điều có chứa từ khoá",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def forget(ctx: discord.ApplicationContext, keyword: str):
    await ctx.respond(f"Cecilia đã quên {core.forget(keyword)} điều.", ephemeral=True)


@bot.slash_command(
    description="Cecilia phát âm thanh soundboard (cần ID âm thanh)",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def sound(ctx: discord.ApplicationContext, sound_id: str):
    if not ctx.voice_client:
        return await ctx.respond("Cecilia chưa ở trong voice!", ephemeral=True)
    await bot.http.request(
        discord.http.Route(
            "POST", "/channels/{channel_id}/send-soundboard-sound",
            channel_id=ctx.voice_client.channel.id,
        ),
        json={"sound_id": sound_id, "source_guild_id": str(ctx.guild.id)},
    )
    await ctx.respond("Bùm!", ephemeral=True)


@bot.slash_command(
    description="Thêm bài hát vào hàng đợi",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def play(
    ctx: discord.ApplicationContext,
    query: discord.Option(str, "Link hoặc tên bài hát", max_length=500),
):
    guild_id = ctx.guild.id
    vc = ctx.voice_client
    if not vc or not vc.is_connected():
        print(f"[music][{guild_id}] /play rejected: Cecilia is not connected to voice", flush=True)
        return await ctx.respond("Cecilia chưa ở trong voice. Dùng /join trước nhé!", ephemeral=True)
    await ctx.defer()
    print(f"[music][{guild_id}] resolving /play query={query[:180]!r}", flush=True)
    try:
        _, title, _, source_name = await asyncio.to_thread(resolve_music_stream, query)
    except Exception as e:
        print(
            f"[music][{guild_id}] /play resolve failed query={query[:180]!r}: "
            f"{type(e).__name__}: {_safe_music_error(e)[:700]}",
            flush=True,
        )
        return await ctx.followup.send(
            f"Cecilia không mở được bài này ({type(e).__name__}): {_safe_music_error(e)[:250]}"
        )

    if vc.is_playing() and guild_id not in music_tokens:
        print(f"[music][{guild_id}] /play rejected: Cecilia is speaking", flush=True)
        return await ctx.followup.send("Cecilia đang nói; thử /play lại sau vài giây nhé.")
    track = {
        "query": query.strip(),
        "title": title,
        "source": source_name,
        "requested_by": ctx.author.display_name,
    }
    queue = music_queues.setdefault(guild_id, deque())
    queue.append(track)
    print(
        f"[music][{guild_id}] queued source={source_name} {title} by {ctx.author.display_name}",
        flush=True,
    )
    music_channels[guild_id] = ctx.channel
    if guild_id in music_tokens:
        return await ctx.followup.send(
            f"Đã thêm **{title[:180]}** vào queue ở vị trí **{len(queue)}**. Dùng `/queue` để xem danh sách."
        )
    started = await play_next_music(guild_id, vc, announce=False)
    if not started:
        return await ctx.followup.send("Không phát được bài nào trong queue. Dùng `/play` để thử bài khác.")
    await ctx.followup.send(
        f"Đang phát **{started['title'][:180]}** từ {started.get('source', source_name)}. "
        "Cecilia tạm ngừng nghe voice khi phát nhạc; dùng `/stopmusic` để dừng."
    )


@bot.slash_command(
    description="Xem bài đang phát và hàng đợi nhạc",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def queue(ctx: discord.ApplicationContext):
    guild_id = ctx.guild.id
    current = music_current.get(guild_id)
    waiting = list(music_queues.get(guild_id, ()))
    if not current and not waiting:
        return await ctx.respond("Queue đang trống.", ephemeral=True)
    lines = []
    if current:
        lines.append(f"**Đang phát:** {current['title']} · {current.get('source', 'không rõ nguồn')}")
    if waiting:
        lines.append("**Đang chờ:**")
        lines.extend(
            f"{i}. {track['title']} · {track.get('source', 'không rõ nguồn')} · thêm bởi {track['requested_by']}"
            for i, track in enumerate(waiting, 1)
        )
    await ctx.respond("\n".join(lines)[:1900], ephemeral=True)


@bot.slash_command(
    description="Bỏ bài đang phát và chuyển sang bài kế tiếp",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def skip(ctx: discord.ApplicationContext):
    guild_id = ctx.guild.id
    vc = ctx.voice_client
    if guild_id not in music_tokens or not vc:
        return await ctx.respond("Hiện không có bài nhạc nào để bỏ qua.", ephemeral=True)
    music_tokens.pop(guild_id, None)
    music_current.pop(guild_id, None)
    if vc.is_playing() or vc.is_paused():
        vc.stop()
    next_track = await play_next_music(guild_id, vc, announce=False)
    if next_track:
        await ctx.respond(
            f"Đã bỏ qua. Đang phát **{next_track['title'][:180]}** từ {next_track.get('source', 'nguồn nhạc')}."
        )
    else:
        await ctx.respond("Đã bỏ qua bài hiện tại; queue đã hết.")


@bot.slash_command(
    description="Xoá các bài đang chờ, giữ bài hiện tại",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def clearqueue(ctx: discord.ApplicationContext):
    guild_id = ctx.guild.id
    removed = len(music_queues.get(guild_id, ()))
    music_queues.pop(guild_id, None)
    await ctx.respond(f"Đã xoá {removed} bài đang chờ. Bài hiện tại vẫn phát tiếp.", ephemeral=True)


@bot.slash_command(
    description="Dừng nhạc và xoá hàng đợi",
    contexts={discord.InteractionContextType.guild},
    integration_types={discord.IntegrationType.guild_install},
)
async def stopmusic(ctx: discord.ApplicationContext):
    guild_id = ctx.guild.id
    if guild_id not in music_tokens and not music_queues.get(guild_id):
        return await ctx.respond("Cecilia hiện không phát nhạc.", ephemeral=True)
    music_tokens.pop(guild_id, None)
    music_current.pop(guild_id, None)
    music_queues.pop(guild_id, None)
    music_channels.pop(guild_id, None)
    vc = ctx.voice_client
    if vc and vc.is_connected() and (vc.is_playing() or vc.is_paused()):
        vc.stop()
    await ctx.respond("Đã dừng nhạc. Cecilia nghe voice lại rồi nè!")
    print(f"[music][{guild_id}] stopped by {ctx.author.display_name}", flush=True)


@bot.event
async def on_ready():
    global vtuber_start_task
    print(f"Bot online: {bot.user}")
    if vtuber_start_task is None or vtuber_start_task.done():
        vtuber_start_task = asyncio.create_task(connect_vts_for_bot())


async def connect_vts_for_bot():
    model = core.load_config().get("vtuber_model", "").strip()
    if not model:
        return
    try:
        connected = await asyncio.wait_for(vtuber.connect(), timeout=25)
        if connected:
            if await vtuber.load_model(model):
                print(f"Đã kết nối VTube Studio và tải model {model}.")
            else:
                print(f"VTube Studio đã kết nối nhưng không thấy model: {model}")
        else:
            print(f"Bot không điều khiển được model VTube Studio: {vtuber.last_error}")
    except Exception as exc:
        print(f"VTube Studio chưa kết nối với bot: {type(exc).__name__}: {exc}")


provider = core.load_config().get("provider")
if provider == "groq" and not os.getenv("GROQ_API_KEY", "").strip():
    raise SystemExit("Thiếu GROQ_API_KEY trong file .env. Tạo khóa miễn phí ở console.groq.com/keys rồi thêm vào .env.")
if provider == "ollama":
    try:
        models = httpx.get("http://127.0.0.1:11434/api/tags", timeout=3).json().get("models", [])
    except httpx.HTTPError:
        raise SystemExit("Hãy mở Ollama trước khi chạy bot.")
    needed = core.load_config()["model"]
    if not any(m.get("name") == needed for m in models):
        raise SystemExit(f"Chưa có model {needed}. Mở Terminal và chạy: ollama pull {needed}")

bot.run(os.environ["DISCORD_TOKEN"])
