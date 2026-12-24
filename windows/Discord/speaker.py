from preferences import instruction
import os,sys,json,time,io,wave,winsound,re,urllib.request
from pathlib import Path
import numpy as np
from audio import speak
home=Path(os.environ['APPDATA'])/'CeciliaMyDay'
home.mkdir(exist_ok=True,parents=True)
def answer(q,history=(),screen=None):
    if screen:
        import vision
        return dict(reply=vision.describe(screen,q,instruction('voice'),True),emotion='idle')
    emotions=['happy','shy','sad','surprise','think','sway','nervous','shock','shake','write','bashful','angry','wink','sleepy','laugh','nod','idle']
    schema=dict(type='object',properties=dict(reply=dict(type='string'),emotion=dict(type='string',enum=emotions)),required=['reply','emotion'])
    body=dict(format=schema,model='qwen3.5:4b',think=False,stream=False,options=dict(num_predict=220,num_ctx=4096),messages=[dict(role='system',content='Trả JSON với reply là lời nói và emotion là nét mặt phù hợp cảm xúc, ví dụ sway khi chào, write khi ghi chép, think khi suy nghĩ, nod khi đồng ý, shake khi từ chối, sad khi an ủi, wink khi trêu. Bạn tên Cecilia, trợ lý VTuber của Kai. Hãy trả lời chính xác, tự nhiên bằng tiếng Việt, tối đa 3 câu ngắn để đọc thành tiếng. Không dùng emoji, ký hiệu Markdown hay lời dẫn. Không tự nhận đã thực hiện hành động.'+instruction('voice')),*history[-10:],dict(role='user',content=q)])
    req=urllib.request.Request('http://127.0.0.1:11434/api/chat',json.dumps(body).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=160) as r:return json.loads(json.load(r)['message']['content'])
def signal(levels,text,chosen=None):
    mood='happy'
    for pattern,kind in [('chào|tạm biệt','sway'),('haha|hihi','laugh'),('ngủ ngon','sleepy'),('nháy mắt','wink'),('hồi hộp','nervous'),('hết hồn','shock'),('ghi chú|ghi chép','write'),('ngại|xấu hổ','shy'),('giận|tức quá','angry'),('buồn|khóc','sad'),('bất ngờ|trời ơi','surprise'),('suy nghĩ','think')]:
        if re.search(pattern,text,re.I):mood=kind;break
    if re.search(r'xin chào|^chào|hello|^hi\b|tạm biệt',text,re.I):chosen='sway'
    elif re.search(r'lắc đầu|^(không|chưa|sai rồi)|không đồng ý',text,re.I):chosen='shake'
    elif re.search(r'gật đầu|^(vâng|ừ|đúng|dạ|ok|được)|đồng ý',text,re.I):chosen='nod'
    (home/'avatar-event.json').write_text(json.dumps(dict(time=int(time.time()*1000),kind=chosen or mood,levels=levels)))
def play(text,volume,chosen=None):
    clean=re.sub(r'https?://\S+|<[@#:][^>]+>|[^\w\s.,!?;:…\-]',' ',text).strip()
    if not clean:raise ValueError()
    data=np.frombuffer(speak(clean[:650]),dtype='<i2').astype(np.float32)
    if not data.size or not np.max(np.abs(data)):raise ValueError()
    levels=[min(1, float(np.sqrt(np.mean(block**2)))/4200) for block in np.array_split(data,int(np.ceil(data.size/4800)))]
    buf=io.BytesIO()
    with wave.open(buf,'wb') as w:
        w.setparams((2,2,48000,0,'NONE','NONE'))
        w.writeframes((data*(volume/100)).astype('<i2').tobytes())
    signal(levels,text,chosen)
    print('playing',len(levels),flush=True)
    winsound.PlaySound(buf.getvalue(),winsound.SND_MEMORY|winsound.SND_NODEFAULT)
    print('finished',flush=True)
if __name__=='__main__':
    job=json.load(sys.stdin)
    if 'voice' in job:
        import audio
        audio.prefs=lambda: job
    if job['mode']=='ask':
        signal([], '', 'think')
        result=answer(job['text'])
        job.update(text=result['reply'],emotion=result['emotion'])
        print(json.dumps(job['text']),flush=True)
    play(job['text'],job['volume'],job.get('emotion'))









