"""
App VTuber chạy trên máy (Windows/Mac), không đăng nhập Discord bằng token.
Bạn tự mở Discord bằng tài khoản phụ; app nghe/nói qua cáp âm thanh ảo.

Discord -> cáp vào (audio_in) -> [nghe -> Whisper -> Claude -> TTS] -> cáp ra (audio_out) -> mic Discord
VTube Studio lấy cáp ra làm micro để nhép miệng; cảm xúc điều khiển qua VTube Studio API.

  python vtuber_local.py              chạy
  python vtuber_local.py --devices    xem tên thiết bị âm thanh
  python vtuber_local.py --models     xem các model trong VTube Studio
  python vtuber_local.py --model Tên  đổi model VTuber (và nhớ cho lần sau)
  python vtuber_local.py --memory     xem trí nhớ | --forget TừKhoá  xoá điều đã nhớ
"""
import argparse
import asyncio
import os
import subprocess
import sys

import numpy as np
import sounddevice as sd
from scipy.signal import resample_poly

import mimi_core as core
from vtuber import VTuber

RATE = 48000
BLOCK = RATE // 10          # 0.1 giây
SPEECH_RMS = 0.015          # tăng nếu nghe nhầm tiếng ồn, giảm nếu không nghe thấy
SILENCE_SEC = 0.5
MIN_SEC = 0.5
MAX_SEC = 15
MACPORTS_FFMPEG = "/opt/local/bin/ffmpeg"
FFMPEG = MACPORTS_FFMPEG if os.path.isfile(MACPORTS_FFMPEG) else "ffmpeg"

speaking = False
OUT_ID = None
vt = VTuber()


def find(name: str, kind: str) -> int:
    for i, d in enumerate(sd.query_devices()):
        if name.lower() in d["name"].lower() and d[f"max_{kind}_channels"] > 0:
            return i
    sys.exit(f"Không thấy thiết bị '{name}'. Chạy --devices rồi sửa audio_in/audio_out trong config.json")


async def speak(text: str):
    path = await core.synth(text)
    try:
        raw = subprocess.run(
            [FFMPEG, "-v", "quiet", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"],
            capture_output=True,
            check=True,
        ).stdout
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    data = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
    await asyncio.to_thread(lambda: (sd.play(data, RATE, device=OUT_ID), sd.wait()))


async def handle(audio: np.ndarray):
    global speaking
    try:
        pcm = resample_poly(audio, 1, 3).astype(np.float32)  # 48k -> 16k cho Whisper
        text = await asyncio.to_thread(core.transcribe, pcm)
        if len(text) < 3:
            return
        print("Nghe:", text)
        emotion, reply = await core.think(text)
        print(f"Mimi [{emotion}]:", reply)
        await vt.emote(emotion)
        await speak(reply)
        await vt.reset()
    except Exception as e:
        print("Lỗi:", e)
    finally:
        await asyncio.sleep(0.5)  # tránh tự nghe lại tiếng mình
        speaking = False


async def run():
    global speaking, OUT_ID
    cfg = core.load_config()
    in_id, OUT_ID = find(cfg["audio_in"], "input"), find(cfg["audio_out"], "output")
    await vt.connect()
    if cfg["vtuber_model"]:
        await vt.load_model(cfg["vtuber_model"])

    loop = asyncio.get_running_loop()
    q: asyncio.Queue = asyncio.Queue()

    def cb(indata, frames, t, status):
        loop.call_soon_threadsafe(q.put_nowait, indata.copy())

    buf, quiet, talking = [], 0.0, False
    with sd.InputStream(device=in_id, channels=2, samplerate=RATE, blocksize=BLOCK, callback=cb):
        print("Mimi đang nghe... (Ctrl+C để thoát)")
        while True:
            block = await q.get()
            if speaking:  # đang suy nghĩ/nói thì bỏ qua âm thanh vào
                buf, talking, quiet = [], False, 0.0
                continue
            mono = block.mean(axis=1)
            loud = float(np.sqrt((mono ** 2).mean())) > SPEECH_RMS
            if loud:
                talking, quiet = True, 0.0
            elif talking:
                quiet += 0.1
            if talking:
                buf.append(mono)
                total = len(buf) * 0.1
                if quiet >= SILENCE_SEC or total >= MAX_SEC:
                    audio = np.concatenate(buf)
                    buf, talking, quiet = [], False, 0.0
                    if total - quiet >= MIN_SEC:
                        speaking = True
                        asyncio.create_task(handle(audio))


async def admin(args):
    await vt.connect()
    if args.models:
        for m in await vt.models():
            print("-", m["modelName"])
    if args.model:
        if await vt.load_model(args.model):
            core.save_config(vtuber_model=args.model)
            print("Đã đổi model:", args.model)
        else:
            print("Không thấy model đó. Dùng --models để xem danh sách.")
    await vt.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--devices", action="store_true")
    p.add_argument("--models", action="store_true")
    p.add_argument("--model")
    p.add_argument("--memory", action="store_true", help="xem những điều Mimi đã nhớ")
    p.add_argument("--forget", help="xoá mọi điều nhớ có chứa từ khoá này")
    a = p.parse_args()
    if a.devices:
        print(sd.query_devices())
    elif a.memory:
        for f in core.facts():
            print("-", f)
    elif a.forget:
        print("Đã xoá", core.forget(a.forget), "mục")
    elif a.models or a.model:
        asyncio.run(admin(a))
    else:
        asyncio.run(run())
