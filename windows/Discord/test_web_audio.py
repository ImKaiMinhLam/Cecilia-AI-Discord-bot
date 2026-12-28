import io
import unittest
import wave
from email.message import Message
from types import SimpleNamespace
from unittest.mock import patch
import music


class Response(io.BytesIO):
    status = 200
    def __init__(self, data, kind="audio/wav"):
        super().__init__(data)
        self.headers = Message()
        self.headers["Content-Type"] = kind
        self.total = len(data)
        self.first = None
    @property
    def length(self):
        return self.total - self.tell()
    def read1(self, size):
        return self.read(min(size, 4096))


class WebTests(unittest.TestCase):
    def test_early_play(self):
        data = io.BytesIO()
        with wave.open(data, "wb") as w:
            w.setparams((2, 2, 48000, 0, "NONE", "NONE"))
            w.writeframes(bytes(192000 * 8))
        r = Response(data.getvalue())
        class Sink(io.BytesIO):
            def write(self, b):
                if r.first is None:
                    r.first = r.tell()
                return super().write(b)
        sink = Sink()
        with patch("media.socket.getaddrinfo",return_value=[(0,0,0,0,("1.1.1.1",0))]), \
             patch("media.http.client.HTTPSConnection") as conn, \
             patch("music.sys.stdout",SimpleNamespace(buffer=sink)):
            conn.return_value.getresponse.return_value = r
            music.play({"url":"https://example.org/test.wav"})
        self.assertTrue(r.closed)
        self.assertLess(r.first, r.total // 2)
        self.assertEqual(len(sink.getvalue()), 192000 * 8)
        print("First PCM bytes after", r.first, "of", r.total, "input bytes")

    def test_limit(self):
        s=music.WebAudio(Response(bytes(42)), 32)
        self.assertEqual(len(s.read()),12)
        with self.assertRaises(ValueError):
            s.read()

    def test_reject_html(self):
        with self.assertRaises(ValueError):
            music.stream_web(Response(b'<html>Not audio</html>'), 65536)

    def test_reject_local(self):
        with self.assertRaises(ValueError):
            music.play({"url":"http://127.0.0.1/test.mp3"})

if __name__=="__main__":
    unittest.main()
