import sys,io,json,av,os
from pathlib import Path
from media import read
import subprocess, shutil

def ffmpeg_path():
    found=shutil.which("ffmpeg")
    if found or os.name!="nt":
        return found
    root=Path(os.environ["LOCALAPPDATA"])/"Microsoft/WinGet/Packages"
    return next(root.glob("Gyan.FFmpeg.Essentials_*/ffmpeg-*/bin/ffmpeg.exe"),None)

def audio_format(data):
    if data.startswith(b'RIFF'):fmt='wav'
    elif data.startswith(b'OggS'):fmt='ogg'
    elif data.startswith(b'fLaC'):fmt='flac'
    elif data[4:8]==b'ftyp':fmt='mov'
    elif data.startswith(b'ID3') or data[:1]==b'\xff':fmt='mp3'
    else:raise ValueError('Unsupported audio format')
    return fmt


class WebAudio:
    # File-like input for FFmpeg/PyAV. The decoder never receives a remote URL.
    def __init__(self, response, limit):
        self.response = response
        self.remaining = limit
        self.prefix = response.read(12)
        self.remaining -= len(self.prefix)
        if self.remaining < 0:
            raise ValueError("Audio exceeds permitted size")

    def read(self, size=32768):
        if size < 0:
            size = 32768
        if self.prefix:
            part, self.prefix = self.prefix[:size], self.prefix[size:]
            return part
        if not size:
            return b""
        data = self.response.read1(min(size, self.remaining + 1))
        self.remaining -= len(data)
        if self.remaining < 0:
            raise ValueError("Audio exceeds permitted size")
        if not data and getattr(self.response, "length", None):
            raise EOFError("Incomplete audio response")
        return data


def stream_web(response, limit):
    source = WebAudio(response, limit)
    fmt = audio_format(source.prefix)
    if fmt == 'mov':
        # Some M4A files keep the index at the end and require seeking.
        cache = io.BytesIO()
        while block := source.read():
            cache.write(block)
        cache.seek(0)
        return decode(cache, fmt)
    return decode(source, fmt)


def play_open(index):
    # Only stream the pinned public-domain recordings. No arbitrary stream URLs.
    import http.client, ssl, certifi
    from urllib.parse import urlsplit
    tracks=json.loads(Path(__file__).with_name('open-music.json').read_text('utf8'))
    if type(index) is not int or not 0<=index<len(tracks):raise ValueError()
    row=tracks[index]
    url=urlsplit(row['url'])
    sources={('CC0','upload.wikimedia.org'):'/wikipedia/commons/',
             ('Public domain','www.tomlehrersongs.org'):'/wp-content/uploads/2021/10/'}
    prefix=sources.get((row['license'],url.netloc))
    if not prefix or url.scheme!='https' or not url.path.startswith(prefix):raise ValueError()
    fmt={'.ogg':'ogg','.oga':'ogg','.mp3':'mp3','.wav':'wav'}[Path(url.path).suffix]
    ctx=ssl.create_default_context()
    ctx.load_verify_locations(certifi.where())
    c=http.client.HTTPSConnection(url.hostname,timeout=18,context=ctx)
    try:
        c.request('GET',url.path,headers={'User-Agent':'CeciliaStudio/1.0 (https://github.com/ImKaiMinhLam/Cecilia-AI-Discord-bot)'})
        with c.getresponse() as stream:
            if stream.status!=200:raise RuntimeError(stream.status)
            decode(stream,fmt)
    finally:c.close()

def play(job):
    if 'openId' in job:return play_open(job['openId'])
    if job.get('url'):
        return read(job['url'],audio=True,stream_audio=stream_web)
    else:
        folder=Path('Music').resolve()
        if job.get('relative'):
            cfg=Path(os.environ['APPDATA'])/'CeciliaMyDay'/'music-folder.json'
            folder=Path(json.loads(cfg.read_text('utf8'))).resolve(strict=True)
            path=(folder/job['relative']).resolve(strict=True)
        else:
            path=(folder/job['file']).resolve(strict=True)
        if not path.is_relative_to(folder) or path.name!=job['file'] or path.suffix.lower() not in {'.mp3','.ogg','.opus','.wav','.m4a','.flac'} or not path.is_file() or path.stat().st_size>33554432:raise ValueError()
        data=path.read_bytes()
    fmt=audio_format(data)
    executable = ffmpeg_path()
    if executable and sys.stdout is sys.__stdout__:
        subprocess.run([str(executable), "-nostdin", "-v", "error",
                        "-protocol_whitelist", "file", "-f", fmt, "-i", str(path),
                        "-map", "0:a:0", "-t", "1200", "-ac", "2", "-ar", "48000",
                        "-f", "s16le", "pipe:1"], check=True, stdout=sys.stdout.buffer,
                       creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        return
    decode(io.BytesIO(data),fmt)

def decode(source,fmt):
    options={'protocol_whitelist':'none'}
    if isinstance(source, WebAudio):
        options.update(probesize='32768', analyzeduration='250000')
    with av.open(source,format=fmt,options=options) as src:
        res=av.AudioResampler(format='s16',layout='stereo',rate=48000)
        samples=0
        for frame in src.decode(audio=0):
            for out in res.resample(frame):
                samples+=out.samples
                if samples>48000*1200:return
                sys.stdout.buffer.write(bytes(out.planes[0])[:out.samples*4])
        for out in res.resample(None):sys.stdout.buffer.write(bytes(out.planes[0])[:out.samples*4])
if __name__=='__main__':play(json.load(sys.stdin))
