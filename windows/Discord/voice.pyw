import tkinter as tk,subprocess,sys,os,time,json,threading,queue
from tkinter import ttk
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
home=Path(os.environ['APPDATA'])/'CeciliaMyDay'
home.mkdir(parents=True,exist_ok=True)
root=globals().get('host') or tk.Tk();root.title('Cecilia • Giọng nói');root.geometry('570x435');root.minsize(490,410)
root.option_add('*Font','{Segoe UI} 11')
tk.Label(root,text='Cecilia  •  Giọng nói',font=('Segoe UI',18,'bold'),fg='#5933aa').pack(pady=(14,4))
tk.Label(root,text='Nhập lời thoại hoặc câu hỏi cho Cecilia').pack()
box=tk.Text(root,height=4,font=('Segoe UI',12),wrap='word',padx=8,pady=8)
box.pack(fill='x',padx=20,pady=8)
row=ttk.Frame(root);row.pack()
state=tk.StringVar(value='Sẵn sàng');vol=tk.IntVar(value=55);auto=tk.BooleanVar(value=False)
events=queue.Queue();proc=None
def stop():
    global proc
    if proc and proc.poll() is None:proc.terminate()
    proc=None
    (home/'avatar-event.json').write_text(json.dumps(dict(time=int(time.time()*1000),levels=[],kind='idle')))
    state.set('Đã dừng')
def start(mode,text=None):
    global proc
    text=text or box.get('1.0','end').strip()
    if not text:return
    if proc:stop()
    proc=subprocess.Popen([sys.executable,'-X','utf8','speaker.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    proc.stdin.write(json.dumps(dict(text=text[:1200],mode=mode,volume=vol.get())).encode());proc.stdin.close()
    state.set('Đang hỏi Ollama…' if mode=='ask' else 'Đang tạo giọng nói…')
    def worker(p):
        for line in p.stdout:events.put((p,line.decode().strip()))
        events.put((p,p.wait()))
    threading.Thread(target=worker,args=(proc,),daemon=True).start()
def update():
    global proc
    while not events.empty():
        p,x=events.get()
        if p!=proc:continue
        if isinstance(x,int):
            state.set('Đã nói xong' if x==0 else 'Không phát được. Kiểm tra thiết bị âm thanh và Ollama.')
            proc=None
        elif x.startswith('"'):reply.set(json.loads(x)[:210])
        elif x.startswith('playing'):state.set('Cecilia đang nói…')
    flag=home/'voice-auto'
    if auto.get() and (not flag.exists() or time.time()-flag.stat().st_mtime>2):flag.touch()
    if not auto.get() and flag.exists():flag.unlink(missing_ok=True)
    incoming=home/'public-speech.json'
    if incoming.exists():
        try:
            job=json.loads(incoming.read_text(encoding='utf8'));incoming.unlink()
            if auto.get() and not proc and abs(time.time()-job['time'])<8:start('read',job['text'])
        except (ValueError,OSError):pass
    root.after(100,update)
for title,fn in [('Đọc nguyên văn',lambda:start('read')),('Hỏi Cecilia',lambda:start('ask')),('Dừng nói',stop)]:
    ttk.Button(row,text=title,command=fn).pack(side='left',padx=4)
volume=ttk.Frame(root);volume.pack(pady=(10,2))
tk.Label(volume,text='Âm lượng').pack(side='left')
tk.Scale(volume,variable=vol,from_=0,to=100,orient='horizontal',length=245).pack(side='left')
ttk.Checkbutton(root,text='Đọc câu trả lời công khai của bot Discord',variable=auto).pack()
tk.Label(root,textvariable=state,fg='#5933aa').pack(pady=5)
reply=tk.StringVar()
tk.Label(root,textvariable=reply,wraplength=510,justify='left').pack()
box.bind('<Control-Return>',lambda e:start('ask'))
root.protocol('WM_DELETE_WINDOW',lambda:(stop(),root.destroy()))
box.focus_set();update()
if '--hello' in sys.argv:root.after(450,lambda:start('read','Chào Kai, mình là Cecilia. Giờ mình nói được rồi nè!'))
root.mainloop() if __name__=='__main__' else None


