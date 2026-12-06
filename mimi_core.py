"""Lõi dùng chung cho bot Discord và app VTuber: config, persona, memory, Claude, STT, TTS."""
import asyncio
import base64
import certifi
import json
import os
import re
import sys
import tempfile
import subprocess

# Python.org's macOS framework may ship without a default OpenSSL trust file.
# Use the project environment's CA bundle so Discord and Edge TTS can verify TLS.
os.environ.setdefault("SSL_CERT_FILE", certifi.where())

import anthropic
import edge_tts
import httpx
from dotenv import load_dotenv

BASE = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE, ".env"))

MAC = sys.platform == "darwin"
ASSISTANT_NAME = "Cecilia"
DEFAULTS = {
    "provider": "anthropic",
    "model": "claude-haiku-5-5",
    "memory_model": "claude-haiku-5-5",
    "join_greeting": "Chào mọi người, Cecilia đến rồi nè!",
    "address_style": "Cecilia xưng là Cecilia, gọi người đang nói là bạn.",
    "response_style": "",
    "auto_memory": True,              # tự ghi nhớ điều quan trọng (đặt false để tắt)
    "stt_language": "auto",           # "auto" (Việt/Anh) hoặc "vi" / "en"
    "whisper_model": "small",
    # --- giọng nói ---
    "tts_provider": "edge",           # "edge" hoặc "gpt-sovits" (chỉ áp dụng cho tiếng Anh)
    "tts_voice_vi": "vi-VN-HoaiMyNeural",
    "tts_voice_en": "en-US-JennyNeural",
    "tts_pitch": "+12Hz",             # tăng để giọng cao, dễ thương hơn
    "tts_rate": "+6%",
    "sovits_url": "http://127.0.0.1:9880/tts",
    "sovits_ref_audio": "",           # đường dẫn file giọng mẫu (trên máy chạy server GPT-SoVITS)
    "sovits_prompt_text": "",         # lời nói trong file giọng mẫu
    # --- VTuber ---
    "vtuber_model": "",
    # tên thiết bị âm thanh ảo (chạy app với --devices để xem tên thật trên máy bạn)
    "audio_in": "BlackHole 16ch" if MAC else "CABLE-A Output",
    "audio_out": "BlackHole 2ch" if MAC else "CABLE-B Input",
}
EMOTIONS = ["vui", "ngại", "giận", "buồn", "bất ngờ", "bình thường"]
DEFAULT_PERSONA = (
    "Bạn là Cecilia, một AI VTuber nữ đáng yêu, tinh nghịch, hài hước. "
    "Trả lời 1-2 câu ngắn, không emoji, không markdown."
)
MAX_FACTS = 80

CONFIG_PATH = os.path.join(BASE, "config.json")
MEMORY_PATH = os.path.join(BASE, "memory.json")
PERSONA_PATH = os.path.join(BASE, "persona.txt")

VI_CHARS = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.I
)


WAKE_PATTERN = re.compile(
    rf"^\s*(?:(?:hey|hi|ê|này)\s+)?{re.escape(ASSISTANT_NAME)}(?:\s*[,.:!?;—-]\s*|\s+)(.+?)\s*$",
    re.I,
)


def addressed_message(text: str) -> str | None:
    """Return text after Cecilia's wake name, or None if the turn was not addressed to her."""
    match = WAKE_PATTERN.match(text)
    if not match:
        return None
    content = re.sub(r"^(?:ơi|nè)\s*[,.:!?;—-]*\s*", "", match.group(1), flags=re.I).strip()
    return content or None


def detect_lang(text: str) -> str:
    return "vi" if VI_CHARS.search(text) else "en"


def speech_chunks(text: str) -> list[str]:
    """Split short replies at sentence boundaries for captioned, natural TTS playback."""
    return [part.strip() for part in re.split(r"(?<=[.!?。！？])\s+", text.strip()) if part.strip()]


def capture_primary_display() -> bytes:
    """Capture the Mac's main display for an explicitly enabled screen-view feature."""
    if not MAC:
        raise RuntimeError("Chụp màn hình hiện chỉ được hỗ trợ trên macOS.")
    path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            path = f.name
        result = subprocess.run(
            ["/usr/sbin/screencapture", "-x", "-t", "jpg", path],
            capture_output=True,
            timeout=15,
        )
        if result.returncode:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise RuntimeError(detail or f"screencapture thoát với mã {result.returncode}")
        with open(path, "rb") as f:
            frame = f.read()
        if not frame:
            raise RuntimeError("macOS không trả về ảnh màn hình")
        return frame
    finally:
        if path:
            try:
                os.remove(path)
            except OSError:
                pass


def load_config() -> dict:
    cfg = dict(DEFAULTS)
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, encoding="utf-8") as f:
            cfg.update(json.load(f))
    return cfg


def save_config(**changes):
    cfg = {}
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, encoding="utf-8") as f:
            cfg = json.load(f)
    cfg.update(changes)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


# ---- Memory dùng chung (bot và app cùng đọc/ghi một file) ----
def facts() -> list[str]:
    try:
        with open(MEMORY_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _write_facts(items: list[str]):
    tmp = MEMORY_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    os.replace(tmp, MEMORY_PATH)


def remember(fact: str):
    items = facts()
    if fact.strip().lower() not in (x.lower() for x in items):
        items.append(fact.strip())
        _write_facts(items)


def forget(keyword: str) -> int:
    items = facts()
    keep = [x for x in items if keyword.lower() not in x.lower()]
    _write_facts(keep)
    return len(items) - len(keep)


def persona() -> str:
    text = DEFAULT_PERSONA
    if os.path.exists(PERSONA_PATH):
        with open(PERSONA_PATH, encoding="utf-8") as f:
            text = f.read()
    cfg = load_config()
    tags = ", ".join(f"[{e}]" for e in EMOTIONS)
    address_style = cfg.get("address_style", "Cecilia xưng là Cecilia, gọi người đang nói là bạn.")
    response_style = cfg.get("response_style", "").strip()
    custom = f"\nCách xưng hô: {address_style}"
    if response_style:
        custom += f"\nPhong cách trả lời: {response_style}"
    return (
        text
        + "\n\nBạn nói được cả tiếng Việt và tiếng Anh: người đối diện nói ngôn ngữ nào thì trả lời bằng ngôn ngữ đó, "
        "không trộn hai ngôn ngữ trong một câu trừ khi họ làm vậy."
        + f"\nMở đầu mỗi câu trả lời bằng đúng một thẻ cảm xúc, chọn một trong: {tags}. Ví dụ: [vui] Chào bạn nè!"
        + custom
    )


# ---- Não (Anthropic hoặc Groq) ----
_client = None
_tasks: set = set()
history: list[dict] = []
history_sessions: dict[str, list[dict]] = {}
TAG = re.compile(r"^\s*\[([^\]]+)\]\s*")


def _claude() -> anthropic.AsyncAnthropic:
    global _client
    _client = _client or anthropic.AsyncAnthropic()
    return _client


async def _model_text(model: str, max_tokens: int, system: str, messages: list[dict]) -> str:
    """Gọi nhà cung cấp đang chọn trong config và trả về nội dung văn bản."""
    provider = load_config().get("provider", "anthropic")
    if provider == "ollama":
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                "http://127.0.0.1:11434/api/chat",
                json={
                    "model": model,
                    "messages": [{"role": "system", "content": system}, *messages],
                    "stream": False,
                    "think": False,
                    "options": {"num_predict": max_tokens},
                },
            )
        response.raise_for_status()
        content = response.json()["message"]["content"]
        if not isinstance(content, str):
            raise RuntimeError("Ollama không trả về nội dung văn bản")
        return content.strip()

    if provider == "groq":
        api_key = os.getenv("GROQ_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("Thiếu GROQ_API_KEY trong file .env")
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "max_completion_tokens": max_tokens,
                    "reasoning_effort": "low",
                    "include_reasoning": False,
                    "messages": [{"role": "system", "content": system}, *messages],
                },
            )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise RuntimeError("Groq không trả về nội dung văn bản")
        return content.strip()

    msg = await _claude().messages.create(
        model=model, max_tokens=max_tokens, system=system, messages=messages
    )
    return msg.content[0].text.strip()


async def think(
    text: str,
    speaker: str | None = None,
    image: bytes | None = None,
    history_key: str | None = None,
    private: bool = False,
    extra: str = "",
) -> tuple[str, str]:
    """Return an emotion and reply; private sessions keep their own history and memory."""
    cfg = load_config()
    if image and cfg.get("provider") != "ollama":
        raise RuntimeError("Xem ảnh hiện cần Ollama với model có khả năng vision.")
    session = history_sessions.setdefault(history_key, []) if history_key else history
    session.append({"role": "user", "content": f"{speaker}: {text}" if speaker else text})
    del session[:-40]
    mem = [] if private else facts()
    system = persona() + ("\n\nNhững điều bạn nhớ:\n" + "\n".join(f"- {x}" for x in mem) if mem else "")
    if extra:
        system += "\n\n" + extra
    messages = session[-10:].copy()
    if image and messages:
        messages[-1] = {
            **messages[-1],
            "images": [base64.b64encode(image).decode("ascii")],
        }
    raw = await _model_text(cfg["model"], 200, system, messages)
    session.append({"role": "assistant", "content": raw})
    m = TAG.match(raw)
    emotion = m.group(1).strip().lower() if m else "bình thường"
    reply = TAG.sub("", raw, count=1).strip()
    if cfg["auto_memory"] and not private:
        t = asyncio.create_task(_auto_memory(text, speaker, reply))
        _tasks.add(t)
        t.add_done_callback(_tasks.discard)
    return emotion, reply


async def describe_image(image: bytes) -> tuple[str, str]:
    """Mô tả một khung hình share bằng model vision cục bộ, không thêm vào lịch sử chat."""
    cfg = load_config()
    if cfg.get("provider") != "ollama":
        raise RuntimeError("Xem ảnh hiện cần Ollama với model có khả năng vision.")
    raw = await _model_text(
        cfg["model"],
        120,
        persona() + "\nKhi được yêu cầu mô tả khung hình, hãy nói một câu ngắn, chỉ nêu điều nhìn thấy rõ.",
        [{
            "role": "user",
            "content": "Cecilia vừa nhìn thấy nội dung đang được chia sẻ. Hãy mô tả ngắn gọn và tự nhiên.",
            "images": [base64.b64encode(image).decode("ascii")],
        }],
    )
    match = TAG.match(raw)
    emotion = match.group(1).strip().lower() if match else "bình thường"
    return emotion, TAG.sub("", raw, count=1).strip()


# ---- Tự ghi nhớ ----
MEMORY_SYSTEM = (
    "Bạn là bộ lọc trí nhớ cho một AI VTuber. Từ đoạn hội thoại, chỉ trích ra những điều đáng nhớ lâu dài "
    "về người nói: tên hoặc biệt danh, sở thích, điều họ thích hoặc ghét, dự định, chuyện chung đáng nhớ. "
    "Mỗi mục là một câu ngắn, ghi rõ tên người nói nếu có. "
    "KHÔNG lưu: thông tin nhạy cảm (sức khoẻ, tiền bạc, mật khẩu, địa chỉ, số điện thoại, tôn giáo, chính trị, "
    "chuyện riêng tư của người khác), chuyện vặt, hoặc điều đã có trong danh sách đã nhớ. "
    "Chỉ trả về một mảng JSON các chuỗi, hoặc [] nếu không có gì đáng lưu."
)


def _parse_list(text: str) -> list[str]:
    m = re.search(r"\[.*\]", text, re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return []
    return [x.strip() for x in data if isinstance(x, str) and 0 < len(x.strip()) <= 200]


async def _auto_memory(user_text: str, speaker: str | None, reply: str):
    try:
        if len(user_text) < 12:
            return
        known = facts()
        prompt = (
            "Đã nhớ:\n" + ("\n".join(f"- {x}" for x in known) or "(trống)")
            + f"\n\nHội thoại:\n{speaker or 'Người nói'}: {user_text}\nCecilia: {reply}"
        )
        raw = await _model_text(
            load_config()["memory_model"], 200, MEMORY_SYSTEM,
            [{"role": "user", "content": prompt}],
        )
        for fact in _parse_list(raw)[:3]:
            remember(fact)
        if len(facts()) > MAX_FACTS:
            await _consolidate()
    except Exception as e:
        print("Lỗi ghi nhớ:", e)


async def _consolidate():
    """Gộp bớt trí nhớ khi quá dài, giữ lại những điều quan trọng nhất."""
    items = facts()
    raw = await _model_text(
        load_config()["memory_model"], 1500,
        "Gộp các mục trùng lặp, bỏ mục kém quan trọng, giữ tối đa 50 mục ngắn gọn. Chỉ trả về mảng JSON các chuỗi.",
        [{"role": "user", "content": json.dumps(items, ensure_ascii=False)}],
    )
    merged = _parse_list(raw)
    if merged:
        _write_facts(merged[:50])


# ---- Tai (STT) ----
_stt = None


def transcribe(audio) -> str:
    """audio: đường dẫn file hoặc mảng numpy float32 16kHz. Tự nhận Việt/Anh."""
    global _stt
    cfg = load_config()
    if _stt is None:
        from faster_whisper import WhisperModel
        _stt = WhisperModel(cfg["whisper_model"], compute_type="int8")
    lang = None if cfg["stt_language"] == "auto" else cfg["stt_language"]
    segs, info = _stt.transcribe(audio, language=lang, vad_filter=True)
    if lang is None and info.language not in ("vi", "en"):
        probs = dict(getattr(info, "all_language_probs", None) or [])
        best = "en" if probs.get("en", 0) > probs.get("vi", 0) else "vi"
        segs, _ = _stt.transcribe(audio, language=best, vad_filter=True)
    return " ".join(s.text for s in segs).strip()


# ---- Miệng (TTS): tự chọn giọng theo ngôn ngữ của câu trả lời ----
async def _synth_sovits(text: str, cfg: dict) -> str:
    payload = {
        "text": text, "text_lang": "en",
        "ref_audio_path": cfg["sovits_ref_audio"],
        "prompt_text": cfg["sovits_prompt_text"], "prompt_lang": "en",
        "text_split_method": "cut5", "media_type": "wav", "streaming_mode": False,
    }
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.post(cfg["sovits_url"], json=payload)
    r.raise_for_status()
    path = tempfile.mktemp(suffix=".wav")
    with open(path, "wb") as f:
        f.write(r.content)
    return path


async def synth(text: str) -> str:
    """Tạo giọng nói, trả về đường dẫn file âm thanh (người gọi tự xoá)."""
    cfg = load_config()
    lang = detect_lang(text)
    if cfg["tts_provider"] == "gpt-sovits" and lang == "en" and cfg["sovits_ref_audio"]:
        try:
            return await _synth_sovits(text, cfg)
        except Exception as e:
            print("GPT-SoVITS lỗi, tạm dùng giọng edge:", e)
    voice = cfg["tts_voice_vi"] if lang == "vi" else cfg["tts_voice_en"]
    fallback_voice = "vi-VN-NamMinhNeural" if lang == "vi" else "en-US-AriaNeural"
    voices = [voice, voice]
    if fallback_voice != voice:
        voices.append(fallback_voice)
    last_error = None
    for attempt, voice_name in enumerate(voices, start=1):
        path = tempfile.mktemp(suffix=".mp3")
        try:
            await edge_tts.Communicate(
                text, voice_name, rate=cfg["tts_rate"], pitch=cfg["tts_pitch"]
            ).save(path)
            return path
        except Exception as e:
            last_error = e
            try:
                os.remove(path)
            except OSError:
                pass
            print(f"Edge TTS lỗi lần {attempt} ({voice_name}): {e}")
            if attempt < len(voices):
                await asyncio.sleep(1)
    raise RuntimeError(f"Không tạo được giọng nói: {last_error}") from last_error
