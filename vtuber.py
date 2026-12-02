"""Điều khiển model trong VTube Studio: đổi model, bật biểu cảm theo cảm xúc."""
import os

import pyvts

from mimi_core import BASE

TOKEN_PATH = os.path.join(BASE, "vts_token.txt")

# Tên expression/hotkey trong VTube Studio khớp với cảm xúc (tiếng Việt hoặc tiếng Anh đều được)
ALIASES = {
    "vui": ["vui", "happy", "smile", "joy"],
    "ngại": ["ngại", "shy", "blush", "embarrassed"],
    "giận": ["giận", "angry", "mad"],
    "buồn": ["buồn", "sad", "cry"],
    "bất ngờ": ["bất ngờ", "surprised", "shock", "surprise"],
}


class VTuber:
    def __init__(self):
        self.vts = pyvts.vts(plugin_info={
            "plugin_name": "Cecilia",
            "developer": "Cecilia",
            "authentication_token_path": TOKEN_PATH,
        })
        self.ready = False
        self.last_error = ""
        self.current = None  # file expression đang bật

    async def connect(self) -> bool:
        """Cần bật VTube Studio > Settings > Start API. Lần đầu sẽ hiện popup, bấm Allow."""
        try:
            self.ready = False
            try:
                await self.vts.close()
            except Exception:
                pass
            await self.vts.connect()
            had_token = os.path.exists(TOKEN_PATH)
            if had_token:
                await self.vts.read_token()
            else:
                await self.vts.request_authenticate_token()
            self.ready = bool(await self.vts.request_authenticate())
            if not self.ready and had_token:
                # A token issued to the old plugin identity is not reusable after the rename.
                # Ask VTube Studio for a Cecilia token and let the user approve it.
                await self.vts.request_authenticate_token(force=True)
                self.ready = bool(await self.vts.request_authenticate())
            if not self.ready:
                self.last_error = "VTube Studio chưa cấp quyền cho plugin Cecilia. Mở popup của VTube Studio và bấm Allow."
        except Exception as e:
            self.last_error = str(e)
            self.ready = False
            print("Không kết nối được VTube Studio:", e)
        return self.ready

    async def _send(self, name: str, data: dict | None = None):
        return await self.vts.request(self.vts.vts_request.BaseRequest(name, data or {}))

    async def models(self) -> list[dict]:
        if not self.ready:
            return []
        return (await self._send("AvailableModelsRequest"))["data"]["availableModels"]

    async def load_model(self, name: str) -> bool:
        for m in await self.models():
            if m["modelName"].lower() == name.lower():
                await self._send("ModelLoadRequest", {"modelID": m["modelID"]})
                return True
        return False

    async def emote(self, emotion: str):
        """Bật expression (hoặc hotkey) có tên khớp cảm xúc. 'bình thường' thì tắt biểu cảm."""
        if not self.ready:
            return
        if emotion not in ALIASES:
            return await self.reset()
        names = ALIASES[emotion]
        try:
            await self.reset()
            exprs = (await self._send("ExpressionStateRequest", {"details": False}))["data"]["expressions"]
            for e in exprs:
                stem = e["file"].lower().replace(".exp3.json", "")
                if stem in names or e["name"].strip().lower() in names:
                    await self._send("ExpressionActivationRequest", {"expressionFile": e["file"], "active": True})
                    self.current = e["file"]
                    return
            keys = (await self._send("HotkeysInCurrentModelRequest"))["data"]["availableHotkeys"]
            for h in keys:
                if h["name"].strip().lower() in names:
                    await self._send("HotkeyTriggerRequest", {"hotkeyID": h["hotkeyID"]})
                    return
        except Exception as e:
            print("Lỗi biểu cảm:", e)

    async def reset(self):
        """Tắt biểu cảm đang bật, trả mặt về bình thường."""
        if self.ready and self.current:
            try:
                await self._send("ExpressionActivationRequest", {"expressionFile": self.current, "active": False})
            except Exception:
                pass
            self.current = None

    async def close(self):
        try:
            await self.vts.close()
        except Exception:
            pass
