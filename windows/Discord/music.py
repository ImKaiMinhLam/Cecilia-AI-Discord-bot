import sys,io,json,av,os
from pathlib import Path
from media import read
def play(job):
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
    with av.open(io.BytesIO(data),format=fmt,options={'protocol_whitelist':'none'}) as src:
        res=av.AudioResampler(format='s16',layout='stereo',rate=48000)
        samples=0
        for frame in src.decode(audio=0):
            for out in res.resample(frame):
                samples+=out.samples
                if samples>48000*1200:return
                sys.stdout.buffer.write(bytes(out.planes[0])[:out.samples*4])
        for out in res.resample(None):sys.stdout.buffer.write(bytes(out.planes[0])[:out.samples*4])
if __name__=='__main__':play(json.load(sys.stdin))
