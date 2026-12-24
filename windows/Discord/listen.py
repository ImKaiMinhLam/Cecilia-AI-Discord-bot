import sys,os,json,re,time,collections
import numpy as np
import sounddevice as sd
if '--sweet' in sys.argv:
    os.environ.update(HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
import speaker
from faster_whisper import WhisperModel
from faster_whisper.vad import get_vad_model

def emit(kind,value):
    print(json.dumps([kind,value]),flush=True)

def capture(read,vad):
    ring=collections.deque(maxlen=7)
    utterance=[];quiet=0
    while True:
        block=read()
        ring.append(block)
        scores=vad(np.concatenate(ring))
        recent=scores[-5:]
        if not utterance:
            if np.count_nonzero(recent>.48)<2:continue
            utterance=list(ring)
            emit('state','Đang nghe bạn nói…')
        else:
            utterance.append(block)
            quiet=quiet+1 if recent.max()<.32 else 0
            if quiet>=6 or len(utterance)>=190:
                return np.concatenate(utterance)

def transcribe(model,samples):
    segments,_=model.transcribe(samples,language='vi',beam_size=2,condition_on_previous_text=False,temperature=0,vad_filter=True,vad_parameters=dict(min_silence_duration_ms=550,speech_pad_ms=260))
    return ' '.join(s.text.strip() for s in segments if s.no_speech_prob<.8 and s.avg_logprob>-1.25).strip()

def loop(device):
    emit('state','Đang nạp Whisper…')
    model=WhisperModel('small',device='cpu',compute_type='int8',local_files_only=True,cpu_threads=5)
    vad=get_vad_model()
    if '--sweet' in sys.argv:
        emit('state','Đang nạp giọng Cecilia Sweet trên máy…')
        try:
            import sweet_mic
            engine=sweet_mic.load()
            speaker.speak=lambda text:sweet_mic.render(engine,text)
        except Exception as exc:
            emit('error','Không nạp được Cecilia Sweet • '+type(exc).__name__)
            return
    history=[]
    while True:
        try:
            with sd.InputStream(device=device,channels=1,samplerate=16000,dtype='float32',blocksize=2560) as mic:
                emit('state','Mic bật • Cecilia Sweet đang nghe ma ma' if '--sweet' in sys.argv else 'Mic đang bật • Bạn cứ nói nhé')
                def read():
                    a=mic.read(2560)[0][:,0].copy()
                    emit('level',min(100,int(np.sqrt(np.mean(a*a))*1100)))
                    return a
                samples=capture(read,vad)
        except Exception:
            emit('error','Không mở được mic. Chọn mic khác hoặc kiểm tra quyền mic Windows.')
            return
        emit('level',0)
        emit('state','Đang nhận diện lời nói…')
        text=transcribe(model,samples)
        del samples
        if not text:continue
        emit('heard',text)
        if re.fullmatch(r'(?:(?:cecilia|bạn)[ ,]+)?(?:tắt mic(?:rô|ro)?|tắt micro|ngừng nghe|dừng nghe|dừng trò chuyện|ngưng nghe)(?: đi| nhé| nha)?[.!?]*',text,re.I):
            emit('stop','Đã tắt mic theo yêu cầu')
            return
        emit('state','Cecilia đang nghĩ…')
        speaker.signal([],'','think')
        try:
            shot=None
            if re.search(r'(?:nhìn|xem|đọc|kiểm tra)(?: giúp)?(?: anh| em| mình| tớ)?(?: cái)? màn hình',text,re.I) and not re.search(r'đừng|không',text.lower().split('màn hình')[0],re.I):
                if '--screen' not in sys.argv:
                    emit('state','Bạn cần bật quyền xem màn hình trong tab Rảnh tay.')
                    time.sleep(2);continue
                import vision
                emit('state','Đang xem màn hình chính • Ollama cục bộ')
                shot=vision.capture()
            try:result=speaker.answer(text,history,shot)
            finally:shot=None
            reply=result['reply'].strip()
            if not reply:raise ValueError()
        except Exception:
            emit('state','Không kết nối được AI. Kiểm tra Ollama và thử nói lại.')
            time.sleep(3);continue
        history=(history+[dict(role='user',content=text),dict(role='assistant',content=reply)])[-10:]
        emit('reply',reply)
        emit('state','Cecilia đang nói • Mic tạm tắt')
        try:speaker.play(reply,55,result.get('emotion'))
        except Exception:
            emit('state','Không phát được tiếng. Kiểm tra loa mặc định.')
            time.sleep(2)
        time.sleep(.48)
if __name__=='__main__':loop(int(sys.argv[1]))
