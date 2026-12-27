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
        data=read(job['url'],audio=True)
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
    if data.startswith(b'RIFF'):fmt='wav'
    elif data.startswith(b'OggS'):fmt='ogg'
    elif data.startswith(b'fLaC'):fmt='flac'
    elif data[4:8]==b'ftyp':fmt='mov'
    elif data.startswith(b'ID3') or data[:1]==b'\xff':fmt='mp3'
    else:raise ValueError()
    # Local library only. Keep uploaded audio in the existing PyAV decoder.
    executable = ffmpeg_path() if not job.get("url") else None
    if executable and sys.stdout is sys.__stdout__:
        subprocess.run([str(executable), "-nostdin", "-v", "error",
                        "-protocol_whitelist", "file", "-f", fmt, "-i", str(path),
                        "-map", "0:a:0", "-t", "1200", "-ac", "2", "-ar", "48000",
                        "-f", "s16le", "pipe:1"], check=True, stdout=sys.stdout.buffer,
                       creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        return
    decode(io.BytesIO(data),fmt)

def decode(source,fmt):
    with av.open(source,format=fmt,options={'protocol_whitelist':'none'}) as src:
        res=av.AudioResampler(format='s16',layout='stereo',rate=48000)
        samples=0
        for frame in src.decode(audio=0):
            for out in res.resample(frame):
                samples+=out.samples
                if samples>48000*1200:return
                sys.stdout.buffer.write(bytes(out.planes[0])[:out.samples*4])
        for out in res.resample(None):sys.stdout.buffer.write(bytes(out.planes[0])[:out.samples*4])
if __name__=='__main__':play(json.load(sys.stdin))
