"""Giao diện desktop Cecilia VTuber, dùng chung AI và cấu hình với bot Discord."""
from __future__ import annotations

import asyncio
import math
import os
import queue
import shutil
import subprocess
import threading
import tkinter as tk
from tkinter import ttk

import numpy as np
import sounddevice as sd
from scipy.signal import resample_poly

import mimi_core as core
from vtuber import VTuber

RATE = 48_000
BLOCK = RATE // 10
SPEECH_RMS = 0.015
SILENCE_SEC = 0.8
MIN_SEC = 0.5
MAX_SEC = 10


def ffmpeg_path() -> str:
    macports = "/opt/local/bin/ffmpeg"
    return macports if os.path.isfile(macports) else (shutil.which("ffmpeg") or "ffmpeg")


class CeciliaController:
    """Âm thanh, AI và VTube Studio chạy trên một asyncio loop nền."""

    def __init__(self, events: queue.Queue):
        self.events = events
        self.vt = VTuber()
        self.listening = False
        self.turn_active = False
        self.screen_view = False
        self.audio_stream = None
        self.audio_queue: asyncio.Queue | None = None
        self.listener_task: asyncio.Task | None = None
        self.pending_audio: list[np.ndarray] = []
        self.pending_audio_duration = 0.0
        self.audio_flush_task: asyncio.Task | None = None
        self.output_id: int | None = None
        self.output_channels = 2
        self.input_rate = RATE
        self.input_block = BLOCK

    def emit(self, kind: str, *data):
        self.events.put((kind, data))

    async def connect_vts(self):
        if self.vt.ready:
            models = await self.vt.models()
            self.emit("vts", True, "Đã kết nối VTube Studio")
            self.emit("models", [m["modelName"] for m in models])
            return

        self.emit("system", "Đang kết nối VTube Studio… hãy bấm Allow nếu cửa sổ quyền xuất hiện.")
        if not await self.vt.connect():
            self.emit("vts", False, self.vt.last_error or "Không kết nối được. Mở VTube Studio và bật Start API.")
            return
        self.emit("vts", True, "Đã kết nối VTube Studio")
        try:
            models = await self.vt.models()
            names = [m["modelName"] for m in models]
            self.emit("models", names)
            wanted = core.load_config().get("vtuber_model", "")
            if wanted and any(name.lower() == wanted.lower() for name in names):
                await self.load_model(wanted)
        except Exception as exc:
            self.emit("error", f"Đã kết nối nhưng không đọc được danh sách model: {exc}")

    async def load_model(self, name: str):
        if not self.vt.ready:
            self.emit("error", "Hãy kết nối VTube Studio trước.")
            return
        try:
            if await self.vt.load_model(name):
                core.save_config(vtuber_model=name)
                self.emit("model", f"Đã tải model: {name}")
            else:
                self.emit("error", f"Không tìm thấy model “{name}”.")
        except Exception as exc:
            self.emit("error", f"Tải model thất bại: {exc}")

    async def start_listening(self, input_id: int, output_id: int, greeting: str):
        if self.listening:
            return
        if not self.vt.ready:
            raise RuntimeError("Hãy kết nối VTube Studio trước khi bật Cecilia.")

        in_info = sd.query_devices(input_id)
        out_info = sd.query_devices(output_id)
        in_channels = max(1, min(2, int(in_info["max_input_channels"])))
        self.input_rate = int(round(in_info["default_samplerate"])) or RATE
        self.input_block = max(1, round(self.input_rate / 10))
        self.output_channels = max(1, min(2, int(out_info["max_output_channels"])))
        self.output_id = output_id
        self.audio_queue = asyncio.Queue(maxsize=80)
        self.pending_audio.clear()
        self.pending_audio_duration = 0.0
        loop = asyncio.get_running_loop()

        def callback(indata, frames, timing, status):
            chunk = indata.copy()

            def enqueue():
                if self.listening and self.audio_queue and not self.audio_queue.full():
                    self.audio_queue.put_nowait(chunk)

            loop.call_soon_threadsafe(enqueue)

        self.audio_stream = sd.InputStream(
            device=input_id,
            channels=in_channels,
            samplerate=self.input_rate,
            blocksize=self.input_block,
            callback=callback,
        )
        try:
            self.audio_stream.start()
        except Exception as exc:
            self.audio_stream.close()
            self.audio_stream = None
            raise RuntimeError(
                f"Không mở được micro: {exc}. Kiểm tra quyền Microphone cho Python trong "
                "System Settings → Privacy & Security → Microphone."
            ) from exc
        self.listening = True
        self.listener_task = asyncio.create_task(self._listen_loop())
        self.emit("listening", True, f"Đang nghe qua {in_info['name']}")
        if greeting.strip():
            self.turn_active = True
            try:
                await self._say(greeting.strip())
            finally:
                self._clear_audio_queue()
                self.turn_active = False

    async def stop_listening(self):
        self.listening = False
        if self.audio_flush_task and not self.audio_flush_task.done():
            self.audio_flush_task.cancel()
        self.audio_flush_task = None
        self.pending_audio.clear()
        self.pending_audio_duration = 0.0
        if self.audio_stream:
            try:
                self.audio_stream.stop()
                self.audio_stream.close()
            finally:
                self.audio_stream = None
        if self.listener_task:
            self.listener_task.cancel()
            await asyncio.gather(self.listener_task, return_exceptions=True)
            self.listener_task = None
        self.emit("listening", False, "Đã tắt nghe trực tiếp")

    async def _listen_loop(self):
        buf: list[np.ndarray] = []
        quiet = 0.0
        talking = False
        while self.listening and self.audio_queue:
            block = await self.audio_queue.get()
            if self.turn_active:
                buf, quiet, talking = [], 0.0, False
                continue
            mono = block.mean(axis=1)
            loud = float(np.sqrt((mono ** 2).mean())) > SPEECH_RMS
            if loud:
                talking, quiet = True, 0.0
            elif talking:
                quiet += self.input_block / self.input_rate
            if not talking:
                continue
            buf.append(mono)
            duration = len(buf) * self.input_block / self.input_rate
            if quiet >= SILENCE_SEC or duration >= MAX_SEC:
                audio = np.concatenate(buf)
                spoken_duration = max(0.0, duration - quiet)
                buf, quiet, talking = [], 0.0, False
                if spoken_duration >= MIN_SEC:
                    self.pending_audio.append(audio)
                    self.pending_audio_duration += duration
                    if self.audio_flush_task and not self.audio_flush_task.done():
                        self.audio_flush_task.cancel()
                    if self.pending_audio_duration >= MAX_SEC or len(self.pending_audio) >= 4:
                        self.audio_flush_task = asyncio.create_task(self._flush_pending_audio())
                    else:
                        self.audio_flush_task = asyncio.create_task(self._flush_after_pause())

    async def _flush_after_pause(self):
        try:
            await asyncio.sleep(1.6)
            await self._flush_pending_audio()
        except asyncio.CancelledError:
            pass

    async def _flush_pending_audio(self):
        if not self.pending_audio or self.turn_active:
            return
        current = asyncio.current_task()
        if self.audio_flush_task is current:
            self.audio_flush_task = None
        audio = np.concatenate(self.pending_audio)
        self.pending_audio.clear()
        self.pending_audio_duration = 0.0
        self.turn_active = True
        await self._handle_audio(audio)

    async def _handle_audio(self, audio: np.ndarray):
        try:
            divisor = math.gcd(16_000, self.input_rate)
            pcm = resample_poly(audio, 16_000 // divisor, self.input_rate // divisor).astype(np.float32)
            transcript = await asyncio.to_thread(core.transcribe, pcm)
            text = core.addressed_message(transcript)
            if text and len(text) >= 3:
                await self._respond(text)
        except Exception as exc:
            self.emit("error", f"Nghe hoặc trả lời bị lỗi: {exc}")
        finally:
            await asyncio.sleep(0.5)
            self._clear_audio_queue()
            self.turn_active = False

    async def send_text(self, text: str, output_id: int | None, output_channels: int):
        if self.turn_active:
            self.emit("error", "Cecilia đang xử lý câu trước, chờ một chút nhé.")
            return
        if output_id is not None:
            self.output_id = output_id
            self.output_channels = output_channels
        self.turn_active = True
        try:
            await self._respond(text)
        except Exception as exc:
            self.emit("error", f"Cecilia chưa trả lời được: {exc}")
        finally:
            self.turn_active = False

    async def _respond(self, text: str):
        self.emit("user", text)
        image = None
        if self.screen_view:
            if core.load_config().get("provider") != "ollama":
                self.emit("system", "Để Cecilia xem màn hình, hãy chọn Ollama với model có vision trong config.json.")
            else:
                try:
                    image = await asyncio.to_thread(core.capture_primary_display)
                except Exception as exc:
                    self.emit(
                        "system",
                        "Không chụp được màn hình. Mở Cài đặt hệ thống → Quyền riêng tư & Bảo mật → "
                        "Bản ghi âm thanh hệ thống & màn hình, bật Cecilia VTuber hoặc Python.app "
                        "(/Library/Frameworks/Python.framework/Versions/3.14/Resources/Python.app), "
                        f"rồi khởi động lại app. Chi tiết: {exc}",
                    )
        emotion, reply = await core.think(text, image=image)
        await self.vt.emote(emotion)
        try:
            for part in core.speech_chunks(reply) or [reply.strip()]:
                if not part:
                    continue
                self.emit("reply", part)
                await self._say(part)
        finally:
            await self.vt.reset()

    async def _say(self, text: str):
        self.emit("speaking", True)
        try:
            path = await core.synth(text)
            try:
                raw = await asyncio.to_thread(
                    lambda: subprocess.run(
                        [
                            ffmpeg_path(), "-v", "quiet", "-i", path,
                            "-f", "f32le", "-ac", str(self.output_channels),
                            "-ar", str(RATE), "-",
                        ],
                        capture_output=True,
                        check=True,
                    ).stdout
                )
            finally:
                try:
                    os.remove(path)
                except OSError:
                    pass
            data = np.frombuffer(raw, dtype=np.float32)
            data = data.reshape(-1) if self.output_channels == 1 else data.reshape(-1, self.output_channels)
            await asyncio.to_thread(lambda: (sd.play(data, RATE, device=self.output_id), sd.wait()))
        finally:
            self.emit("speaking", False)

    def _clear_audio_queue(self):
        if not self.audio_queue:
            return
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except asyncio.QueueEmpty:
                break

    async def shutdown(self):
        await self.stop_listening()
        await self.vt.close()


class CeciliaApp:
    BG = "#11131a"
    PANEL = "#1b1e29"
    TEXT = "#f4f2f7"
    MUTED = "#aaa8b4"
    ACCENT = "#d88cff"

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Cecilia VTuber Studio")
        self.root.geometry("1020x790")
        self.root.minsize(820, 680)
        self.root.configure(bg=self.BG)
        self.events: queue.Queue = queue.Queue()
        self.controller = CeciliaController(self.events)
        self.loop = asyncio.new_event_loop()
        self.loop_thread = threading.Thread(target=self._run_loop, name="CeciliaAsyncLoop", daemon=True)
        self.loop_thread.start()
        self.closing = False

        self._style()
        self._build()
        self._refresh_devices()
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self.root.after(100, self._poll_events)

    def _style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=self.BG)
        style.configure("Panel.TFrame", background=self.PANEL)
        style.configure("TLabel", background=self.BG, foreground=self.TEXT, font=("Arial", 11))
        style.configure("Panel.TLabel", background=self.PANEL, foreground=self.TEXT, font=("Arial", 11))
        style.configure("Muted.TLabel", background=self.BG, foreground=self.MUTED, font=("Arial", 10))
        style.configure("PanelMuted.TLabel", background=self.PANEL, foreground=self.MUTED, font=("Arial", 10))
        style.configure("Title.TLabel", background=self.BG, foreground=self.TEXT, font=("Arial", 23, "bold"))
        style.configure("TButton", font=("Arial", 10), padding=(10, 7))
        style.configure("Accent.TButton", font=("Arial", 10, "bold"), padding=(12, 8))
        style.map("Accent.TButton", background=[("!disabled", self.ACCENT)], foreground=[("!disabled", "#17111d")])
        style.configure("TCombobox", padding=6)
        style.configure("TCheckbutton", background=self.PANEL, foreground=self.TEXT)

    def _build(self):
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 13))
        ttk.Label(header, text="Cecilia VTuber Studio", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="Chế độ độc lập: nghe micro và điều khiển avatar VTube Studio, không cần Discord.", style="Muted.TLabel").pack(anchor="w", pady=(3, 0))

        cards = ttk.Frame(outer)
        cards.pack(fill="x", pady=(0, 12))
        cards.columnconfigure(0, weight=1)
        cards.columnconfigure(1, weight=1)

        vts = ttk.Frame(cards, style="Panel.TFrame", padding=14)
        vts.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ttk.Label(vts, text="VTube Studio", style="Panel.TLabel", font=("Arial", 13, "bold")).pack(anchor="w")
        self.vts_status = ttk.Label(vts, text="Chưa kết nối", style="PanelMuted.TLabel")
        self.vts_status.pack(anchor="w", pady=(5, 10))
        vts_actions = ttk.Frame(vts, style="Panel.TFrame")
        vts_actions.pack(fill="x")
        self.connect_button = ttk.Button(vts_actions, text="Kết nối VTube Studio", style="Accent.TButton", command=self._connect)
        self.connect_button.pack(side="left")
        self.model_box = ttk.Combobox(vts_actions, state="readonly", width=24)
        self.model_box.pack(side="left", padx=(9, 6), fill="x", expand=True)
        ttk.Button(vts_actions, text="Tải model", command=self._load_model).pack(side="left")

        audio = ttk.Frame(cards, style="Panel.TFrame", padding=14)
        audio.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        ttk.Label(audio, text="Âm thanh", style="Panel.TLabel", font=("Arial", 13, "bold")).pack(anchor="w")
        self.audio_status = ttk.Label(audio, text="Chưa bật nghe", style="PanelMuted.TLabel")
        self.audio_status.pack(anchor="w", pady=(5, 8))
        self.screen_view_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            audio,
            text="Cho phép xem màn hình chính khi trả lời",
            variable=self.screen_view_var,
            command=self._toggle_screen_view,
        ).pack(anchor="w", pady=(0, 7))
        ttk.Button(audio, text="Mở Cài đặt hệ thống", command=self._open_system_settings).pack(anchor="w", pady=(0, 7))
        ttk.Label(audio, text="Đầu vào, nơi Cecilia nghe", style="PanelMuted.TLabel").pack(anchor="w")
        self.input_box = ttk.Combobox(audio, state="readonly")
        self.input_box.pack(fill="x", pady=(2, 6))
        ttk.Label(audio, text="Đầu ra, nơi Cecilia phát giọng", style="PanelMuted.TLabel").pack(anchor="w")
        self.output_box = ttk.Combobox(audio, state="readonly")
        self.output_box.pack(fill="x", pady=(2, 8))
        audio_actions = ttk.Frame(audio, style="Panel.TFrame")
        audio_actions.pack(fill="x")
        self.listen_button = ttk.Button(audio_actions, text="Bắt đầu nghe", style="Accent.TButton", command=self._toggle_listening)
        self.listen_button.pack(side="left")
        ttk.Button(audio_actions, text="Làm mới thiết bị", command=self._refresh_devices).pack(side="left", padx=(8, 0))

        chat = ttk.Frame(outer, style="Panel.TFrame", padding=12)
        chat.pack(fill="both", expand=True, pady=(0, 12))
        chat.columnconfigure(0, weight=1)
        chat.rowconfigure(1, weight=1)
        ttk.Label(chat, text="Hội thoại", style="Panel.TLabel", font=("Arial", 13, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 8))
        transcript_frame = ttk.Frame(chat, style="Panel.TFrame")
        transcript_frame.grid(row=1, column=0, sticky="nsew")
        transcript_frame.rowconfigure(0, weight=1)
        transcript_frame.columnconfigure(0, weight=1)
        self.transcript = tk.Text(
            transcript_frame, wrap="word", state="disabled", height=10,
            bg="#12141c", fg=self.TEXT, insertbackground=self.TEXT,
            relief="flat", padx=12, pady=10, font=("Arial", 11),
        )
        self.transcript.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(transcript_frame, command=self.transcript.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.transcript.configure(yscrollcommand=scroll.set)
        self.transcript.tag_configure("you", foreground="#8fd7ff", spacing1=8)
        self.transcript.tag_configure("cecilia", foreground="#e4a5ff", spacing1=8)
        self.transcript.tag_configure("notice", foreground="#aaa8b4", spacing1=6)
        self.chat_input = ttk.Entry(chat, font=("Arial", 11))
        self.chat_input.grid(row=2, column=0, sticky="ew", pady=(9, 0))
        self.chat_input.bind("<Return>", lambda _event: self._send_text())
        ttk.Button(chat, text="Gửi cho Cecilia", style="Accent.TButton", command=self._send_text).grid(row=2, column=1, padx=(8, 0), pady=(9, 0))

        settings = ttk.Frame(outer, style="Panel.TFrame", padding=12)
        settings.pack(fill="x", pady=(0, 10))
        settings.columnconfigure(1, weight=1)
        settings.columnconfigure(3, weight=1)
        ttk.Label(settings, text="Tùy chỉnh", style="Panel.TLabel", font=("Arial", 12, "bold")).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))
        cfg = core.load_config()
        self.address_entry = self._setting(settings, "Xưng hô", cfg.get("address_style", ""), 1, 0)
        self.style_entry = self._setting(settings, "Phong cách", cfg.get("response_style", ""), 1, 2)
        self.greeting_entry = self._setting(settings, "Lời chào", cfg.get("join_greeting", ""), 2, 0)
        self.greet_on_start = tk.BooleanVar(value=True)
        ttk.Checkbutton(settings, text="Chào khi bật nghe", variable=self.greet_on_start).grid(row=2, column=2, sticky="w", padx=(8, 5), pady=(7, 0))
        ttk.Button(settings, text="Lưu tùy chỉnh", command=self._save_settings).grid(row=2, column=3, sticky="e", pady=(7, 0))

        ttk.Label(outer, text="Mở VTube Studio → Settings → Start API. App nghe từ micro bạn chọn; Discord có thể tắt. Bật checkbox xem màn hình nếu muốn Cecilia dùng ảnh màn hình chính khi trả lời. Để avatar nhép miệng, chọn BlackHole/Dubbing Virtual Device làm đầu ra và chọn thiết bị đó làm micro trong VTube Studio.", style="Muted.TLabel", wraplength=960).pack(anchor="w")

    def _setting(self, parent, label, value, row, column):
        ttk.Label(parent, text=label, style="PanelMuted.TLabel").grid(row=row, column=column, sticky="w", padx=(0, 6), pady=(4, 0))
        entry = ttk.Entry(parent)
        entry.insert(0, value)
        entry.grid(row=row, column=column + 1, sticky="ew", padx=(0, 10), pady=(4, 0))
        return entry

    def _run_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()
        pending = asyncio.all_tasks(self.loop)
        for task in pending:
            task.cancel()
        if pending:
            self.loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
        self.loop.close()

    def _submit(self, coroutine):
        future = asyncio.run_coroutine_threadsafe(coroutine, self.loop)

        def done(result):
            try:
                result.result()
            except Exception as exc:
                self.events.put(("error", (str(exc),)))

        future.add_done_callback(done)
        return future

    def _connect(self):
        self.connect_button.configure(state="disabled")
        self._submit(self.controller.connect_vts())

    def _toggle_screen_view(self):
        self.controller.screen_view = bool(self.screen_view_var.get())
        state = "đã bật" if self.controller.screen_view else "đã tắt"
        self._append("Thông báo", f"Xem màn hình {state}. Chỉ chụp màn hình lúc Cecilia trả lời.", "notice")

    def _open_system_settings(self):
        if not core.MAC:
            self._append("Thông báo", "Quyền chụp màn hình của ứng dụng này chỉ dùng trên macOS.", "notice")
            return
        try:
            subprocess.Popen(["open", "-a", "System Settings"])
            self._append(
                "Thông báo",
                "Trong Cài đặt hệ thống → Quyền riêng tư & Bảo mật → Bản ghi âm thanh hệ thống & màn hình, "
                "bật Cecilia VTuber hoặc Python.app, rồi khởi động lại app.",
                "notice",
            )
        except OSError as exc:
            self._append("Thông báo", f"Không mở được Cài đặt hệ thống: {exc}", "notice")

    def _load_model(self):
        name = self.model_box.get().strip()
        if name:
            self._submit(self.controller.load_model(name))

    def _refresh_devices(self):
        try:
            devices = list(enumerate(sd.query_devices()))
        except Exception as exc:
            self._append("Thông báo", f"Không đọc được thiết bị âm thanh: {exc}", "notice")
            return
        ins = [(i, d) for i, d in devices if d["max_input_channels"] > 0]
        outs = [(i, d) for i, d in devices if d["max_output_channels"] > 0]
        self.input_map = {f"{d['name']}  (#{i})": i for i, d in ins}
        self.output_map = {f"{d['name']}  (#{i})": i for i, d in outs}
        self.input_box["values"] = list(self.input_map)
        self.output_box["values"] = list(self.output_map)
        cfg = core.load_config()
        self.input_box.set(self._initial_device(self.input_map, cfg.get("audio_in", ""), prefer_virtual=False))
        self.output_box.set(self._initial_device(self.output_map, cfg.get("audio_out", "")))

    @staticmethod
    def _preferred(devices, configured):
        for label in devices:
            if configured and configured.lower() in label.lower():
                return label
        return ""

    @classmethod
    def _initial_device(cls, devices, configured, prefer_virtual=True):
        saved = cls._preferred(devices, configured)
        if saved:
            return saved
        if prefer_virtual:
            for label in devices:
                if any(tag in label.lower() for tag in ("blackhole", "dubbing virtual", "vb-cable", "cable-a", "cable-b")):
                    return label
        return next(iter(devices), "")

    def _toggle_listening(self):
        if self.listen_button["text"] == "Tắt nghe":
            self.listen_button.configure(state="disabled")
            self._submit(self.controller.stop_listening())
            return
        input_id = self.input_map.get(self.input_box.get())
        output_id = self.output_map.get(self.output_box.get())
        if input_id is None or output_id is None:
            self._append("Thông báo", "Chọn thiết bị đầu vào và đầu ra trước.", "notice")
            return
        greeting = self.greeting_entry.get().strip() if self.greet_on_start.get() else ""
        self.listen_button.configure(state="disabled")
        self._submit(self.controller.start_listening(input_id, output_id, greeting))

    def _send_text(self):
        text = self.chat_input.get().strip()
        if not text:
            return
        self.chat_input.delete(0, "end")
        output_id = self.output_map.get(self.output_box.get())
        channels = 2
        if output_id is not None:
            channels = max(1, min(2, int(sd.query_devices(output_id)["max_output_channels"])))
        self._submit(self.controller.send_text(text, output_id, channels))

    def _save_settings(self):
        try:
            in_name = self.input_box.get().rsplit("  (#", 1)[0]
            out_name = self.output_box.get().rsplit("  (#", 1)[0]
            core.save_config(
                address_style=self.address_entry.get().strip(),
                response_style=self.style_entry.get().strip(),
                join_greeting=self.greeting_entry.get().strip(),
                audio_in=in_name,
                audio_out=out_name,
            )
            self._append("Thông báo", "Đã lưu tùy chỉnh vào cấu hình dùng chung với bot.", "notice")
        except Exception as exc:
            self._append("Thông báo", f"Không lưu được: {exc}", "notice")

    def _append(self, speaker: str, text: str, tag: str):
        self.transcript.configure(state="normal")
        self.transcript.insert("end", f"{speaker}: {text}\n", tag)
        self.transcript.see("end")
        self.transcript.configure(state="disabled")

    def _poll_events(self):
        while True:
            try:
                kind, data = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "vts":
                ok, message = data
                self.vts_status.configure(text=message, foreground="#84e1ae" if ok else "#ff9999")
                self.connect_button.configure(state="normal", text="Đã kết nối" if ok else "Kết nối VTube Studio")
            elif kind == "models":
                self.model_box["values"] = data[0]
                saved = core.load_config().get("vtuber_model", "")
                if saved in data[0]:
                    self.model_box.set(saved)
                elif data[0] and not self.model_box.get():
                    self.model_box.set(data[0][0])
            elif kind == "model":
                self._append("Thông báo", data[0], "notice")
            elif kind == "listening":
                active, message = data
                self.audio_status.configure(text=message, foreground="#84e1ae" if active else self.MUTED)
                self.listen_button.configure(state="normal", text="Tắt nghe" if active else "Bắt đầu nghe")
                if not active:
                    self._append("Thông báo", message, "notice")
            elif kind == "speaking":
                if data[0]:
                    self.audio_status.configure(text="Cecilia đang nói…", foreground=self.ACCENT)
                elif self.controller.listening:
                    self.audio_status.configure(text="Đang nghe trực tiếp", foreground="#84e1ae")
                else:
                    self.audio_status.configure(text="Sẵn sàng", foreground=self.MUTED)
            elif kind == "user":
                self._append("Bạn", data[0], "you")
            elif kind == "reply":
                self._append("Cecilia", data[0], "cecilia")
            elif kind == "system":
                self._append("Thông báo", data[0], "notice")
            elif kind == "error":
                self.connect_button.configure(state="normal")
                self.listen_button.configure(state="normal")
                self._append("Lỗi", data[0], "notice")
            elif kind == "close_done":
                self.loop.call_soon_threadsafe(self.loop.stop)
                self.root.destroy()
        if not self.closing:
            self.root.after(100, self._poll_events)

    def _close(self):
        if self.closing:
            return
        self.closing = True
        future = self._submit(self.controller.shutdown())

        def closed(_future):
            self.events.put(("close_done", ()))

        future.add_done_callback(closed)


def main():
    root = tk.Tk()
    CeciliaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
