import asyncio
import tempfile
import unittest
import wave
from pathlib import Path

import discord
from classic_voice import Decoder, Player


class FakeVoice:
    def is_connected(self):
        return True

    def play(self, source, after, signal_type):
        self.callback = after

    def stop(self):
        pass


class Silence(discord.AudioSource):
    complete = True

    def __init__(self, job):
        pass

    def read(self):
        return bytes(3840)


class VoiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_queue(self):
        voice = FakeVoice()
        player = Player(voice, 1, Silence)
        a, b = {"file": "a"}, {"file": "b"}
        player.command("play", a)
        player.command("play", b)
        player.command("timer", 10)
        timer = player.timer
        player.command("loop", "one")
        voice.callback(None)
        await asyncio.sleep(0)
        self.assertEqual(player.current, a)
        player.command("loop", "all")
        stale = voice.callback
        player.command("skip", None)
        stale(None)
        await asyncio.sleep(0)
        self.assertEqual(player.current, b)
        self.assertEqual(list(player.queue), [a])
        voice.callback(RuntimeError())
        await asyncio.sleep(0)
        self.assertEqual(player.current, a)
        self.assertFalse(player.queue)
        self.assertIs(player.timer, timer)
        player.command("timer", 0)
        self.assertTrue(timer.cancelled())
        player.command("play", b)
        player.command("clear", None)
        self.assertFalse(player.queue)
        player.schedule(.0001)
        await asyncio.sleep(.03)
        self.assertIsNone(player.current)
        self.assertEqual(player.mode, "off")

    async def test_decoder(self):
        with tempfile.NamedTemporaryFile(dir="Music", suffix=".wav", delete=False) as file:
            path = Path(file.name)
        try:
            with wave.open(str(path), "wb") as wav:
                wav.setparams((2, 2, 48000, 0, "NONE", "NONE"))
                wav.writeframes(bytes(3840 * 5))
            source = Decoder({"file": path.name})
            try:
                encoder = discord.opus.Encoder(signal_type="music")
                while frame := source.read():
                    self.assertEqual(len(frame), 3840)
                    self.assertTrue(encoder.encode(frame, 960))
                self.assertTrue(source.complete)
                self.assertEqual(source.frames, 5)
            finally:
                source.cleanup()
        finally:
            path.unlink()


if __name__ == "__main__":
    unittest.main()
