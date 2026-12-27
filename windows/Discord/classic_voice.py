"""Cecilia Windows voice worker. stdin/stdout carry private JSON lines."""
import asyncio
import json
import os
import subprocess
import sys
import time
from collections import deque
from pathlib import Path

import discord
from discord.voice import VoiceClient

MODES = {"off": "tắt", "one": "một bài", "all": "cả hàng đợi"}


class PlaybackOnly(VoiceClient):
    async def connect(self, **kwargs):
        kwargs["self_deaf"] = True
        await super().connect(**kwargs)


class Decoder(discord.AudioSource):
    def __init__(self, job):
        self.child = None
        self.child = subprocess.Popen(
            [sys.executable, "-X", "utf8", "music.py"], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW)
        self.child.stdin.write(json.dumps(job).encode())
        self.child.stdin.close()
        self.frames = 0
        self.complete = False

    def read(self):
        data = self.child.stdout.read(3840)
        if data:
            self.frames += 1
            return data.ljust(3840, b"\0")
        self.complete = self.child.wait() == 0 and self.frames > 0
        return b""

    def cleanup(self):
        if self.child is None:
            return
        if self.child.poll() is None:
            self.child.kill()
        self.child.wait()
        self.child.stdout.close()
        self.child = None


def title(job):
    return (job.get("file") or job.get("label") or "Âm thanh")[:115]


class Player:
    def __init__(self, vc, owner, decoder=Decoder):
        self.vc, self.owner, self.decoder = vc, owner, decoder
        self.loop = asyncio.get_running_loop()
        self.queue = deque()
        self.current = self.timer = self.token = None
        self.mode = "off"

    def schedule(self, minutes):
        if self.timer:
            self.timer.cancel()
        self.timer = None
        if minutes:
            self.deadline = int(time.time() + minutes * 60)
            self.timer = self.loop.call_later(minutes * 60, self.stop)

    def stop(self):
        self.token = self.current = None
        self.mode = "off"
        self.schedule(0)
        self.queue.clear()
        self.vc.stop()

    def play_next_music(self):
        while self.queue and self.vc.is_connected():
            job = self.queue.popleft()
            token = object()
            source = None
            try:
                source = self.decoder(job)

                def after(error, key=token, audio=source):
                    self.loop.call_soon_threadsafe(self.finish, key, not error and audio.complete)

                self.vc.play(discord.PCMVolumeTransformer(source, volume=0.35),
                             after=after, signal_type="music")
                self.token, self.current = token, job
                return
            except Exception:
                if source:
                    source.cleanup()
        self.stop()

    def finish(self, token, ok, skip=False):
        if token is not self.token or token is None:
            return
        self.token = None
        if skip:
            self.vc.stop()
        if ok and self.mode == "one":
            self.queue.appendleft(self.current)
        elif self.mode == "all" and (ok or (skip and self.queue)):
            self.queue.append(self.current)
        self.current = None
        self.play_next_music()

    def command(self, cmd, arg):
        if cmd == "play":
            if len(self.queue) >= 50:
                return "Hàng đợi đã đủ 50 bài."
            self.queue.append(arg)
            if self.current:
                return f"Đã thêm #{len(self.queue)} • {title(arg)}"
            self.play_next_music()
            return "Đang mở 🎵 " + title(arg) if self.current else "Không mở được âm thanh."
        if not self.current:
            return "Hàng đợi trống."
        if cmd == "stop":
            self.stop()
            return "Đã dừng nhạc."
        if cmd == "skip":
            self.finish(self.token, False, skip=True)
            if not self.current:
                return "Hàng đợi trống."
        if cmd == "clear":
            self.queue.clear()
            return "Đã xóa các bài chờ."
        if cmd == "loop" and arg in MODES:
            self.mode = arg
        if cmd == "timer" and 0 <= arg <= 720:
            self.schedule(arg)
            return f"Sẽ dừng và xóa hàng đợi sau {arg} phút." if arg else "Đã hủy hẹn giờ."
        if cmd in ("pause", "resume"):
            getattr(self.vc, cmd)()
            return "Đã tạm dừng." if cmd == "pause" else "Phát tiếp."
        lines = ["🎵 " + title(self.current), "Lặp: " + MODES[self.mode]]
        if self.timer:
            lines.append(f"Dừng <t:{self.deadline}:R>")
        lines.extend(f"{i}. {title(j)}" for i, j in enumerate(list(self.queue)[:12], 1))
        if len(self.queue) > 12:
            lines.append(f"Còn {len(self.queue)-12} bài.")
        return "\n".join(lines)


class Worker(discord.Client):
    player = None

    async def leave(self):
        p, self.player = self.player, None
        if p:
            p.stop()
            await p.vc.disconnect(force=True)

    async def on_voice_state_update(self, member, before, after):
        async with self.lock:
            p = self.player
            if p and member.guild == p.vc.guild and member.id in (p.owner, self.user.id):
                if p.owner not in p.vc.channel.voice_states or not p.vc.is_connected():
                    await self.leave()

    async def handle(self, uid, channel, cmd, arg=None):
        uid = int(uid)
        ch = self.get_channel(int(channel))
        if not isinstance(ch, discord.VoiceChannel) or uid not in ch.voice_states:
            return "Bạn cần ở trong kênh voice mà Cecilia nhìn thấy."
        p = self.player
        if p and not p.vc.is_connected():
            await self.leave()
            p = None
        if p and (uid != p.owner or ch != p.vc.channel):
            return "Chỉ người gọi Cecilia trong kênh hiện tại mới điều khiển được."
        if cmd == "probe_end" and p and p.current:
            return "Đang phát."
        if cmd in ("leave", "probe_end"):
            await self.leave()
            return "Đã rời voice."
        if not p:
            if cmd not in ("join", "play"):
                return "Chưa có phiên voice."
            perms = ch.permissions_for(ch.guild.me)
            if not (perms.connect and perms.speak):
                return "Cecilia thiếu quyền Connect hoặc Speak."
            try:
                vc = await asyncio.wait_for(
                    ch.connect(cls=PlaybackOnly, timeout=20, reconnect=False), 25)
            except Exception:
                if isinstance(ch.guild.voice_client, PlaybackOnly):
                    await ch.guild.voice_client.disconnect(force=True)
                raise
            if uid not in ch.voice_states:
                await vc.disconnect(force=True)
                return "Bạn đã rời kênh."
            self.player = p = Player(vc, uid)
        if cmd == "join":
            return "Đã kết nối voice Python."
        return p.command(cmd, arg)

    async def serve(self):
        await self.wait_until_ready()
        print(json.dumps({"ready": True}), flush=True)
        while line := await asyncio.to_thread(sys.stdin.readline):
            msg = json.loads(line)
            seq = msg.pop("id")
            try:
                async with self.lock:
                    result = await self.handle(**msg)
            except Exception as exc:
                result = "Lỗi voice Python • " + type(exc).__name__
            print(json.dumps({"id": seq, "result": result}), flush=True)
        await self.leave()
        await self.close()


async def main():
    bot = Worker(intents=discord.Intents(guilds=True, voice_states=True))
    bot.lock = asyncio.Lock()
    token = os.environ.pop("CECILIA_BOT_TOKEN")
    async with asyncio.TaskGroup() as group:
        group.create_task(bot.serve())
        group.create_task(bot.start(token))


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    asyncio.run(main())
