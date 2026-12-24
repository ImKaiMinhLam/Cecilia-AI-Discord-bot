import sys,io,wave,av
from functools import lru_cache
from preferences import prefs
from pathlib import Path
@lru_cache(maxsize=2)
def voice(name):
    from piper_tts import PiperVoice
    return PiperVoice.load(str(Path(__file__).with_name(name+'.onnx')))
def speak(text):
    from piper_tts import SynthesisConfig
    cfg=prefs()
    tone=cfg.get('voice','bright')
    speed=min(1.25,max(.8,float(cfg.get('speed',1))))
    if tone=='fish':
        try:
            import fish_voice
            result=decode(fish_voice.request(text,speed),'mp3')
            if not result:raise ValueError()
            return result
        except Exception:
            if cfg.get('preview'):raise
            tone='sweet'
    use_vivos=tone in ('sweet','soft') and Path(__file__).with_name('vi_VN-vivos-x_low.onnx').exists()
    model=voice('vi_VN-vivos-x_low' if use_vivos else 'vi_VN-vais1000-medium')
    pitch={'sweet':1.075,'soft':1,'bright':1.105}.get(tone,1)
    params=SynthesisConfig(speaker_id=22 if use_vivos else None,length_scale=pitch/speed,noise_scale=.48,noise_w_scale=.55)
    pcm=b''.join(chunk.audio_int16_bytes for chunk in model.synthesize(text,syn_config=params))
    data=io.BytesIO()
    with wave.open(data,'wb') as wav:
        wav.setparams((1,2,round(model.config.sample_rate*pitch),0,'NONE','NONE'))
        wav.writeframes(pcm)
    data.seek(0)
    return decode(data)

def decode(data,fmt='wav'):
    res=av.AudioResampler(format='s16',layout='stereo',rate=48000)
    with av.open(data,format=fmt) as src:
        return b''.join(f.to_ndarray().tobytes() for frame in [*src.decode(audio=0),None] for f in res.resample(frame))
if __name__=="__main__":
    buf=sys.stdin.buffer.read()
    if sys.argv[1]=="say":
        sys.stdout.buffer.write(speak(buf.decode()))
    else:
        import numpy as np
        from faster_whisper import WhisperModel
        x=np.frombuffer(buf[:len(buf)//12*12],dtype="<i2").reshape(-1,6).mean(axis=1).astype("float32")/32768
        m=WhisperModel("small",local_files_only=True,device="cpu",compute_type="int8")
        segments,_=m.transcribe(x,language="vi",initial_prompt="Cecilia, Discord, tiếng Việt.",vad_filter=True,beam_size=2)
        sys.stdout.buffer.write(" ".join(s.text for s in segments).strip().encode())
