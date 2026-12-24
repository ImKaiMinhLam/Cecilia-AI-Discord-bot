import os,sys,time,subprocess,threading,queue,json,tkinter as tk
from tkinter import ttk
from pathlib import Path
import sounddevice as sd
os.chdir(Path(__file__).resolve().parent)
home=Path(os.environ['APPDATA'])/'CeciliaMyDay'
home.mkdir(exist_ok=True,parents=True)
root=globals().get('host') or tk.Tk();root.title('Cecilia • Hội thoại rảnh tay');root.geometry('580x455')
root.configure(bg='#171827');root.minsize(515,430)
root.option_add('*Font','{Segoe UI} 11')
def label(t,color='#eae9ff',size=11):
    tk.Label(root,text=t,bg='#171827',fg=color,font=('Segoe UI',size,'bold'),wraplength=500).pack(pady=4)
sweet_python=Path('.sweet/Scripts/python.exe').resolve()
sweet_enabled=sweet_python.exists() and Path('../Cecilia-Sweet.wav').is_file()
label('Cecilia Sweet • Ngoại tuyến' if sweet_enabled else 'Cecilia • Piper', '#c2acff',22)
state=tk.StringVar(value='Đang khởi động…')
tk.Label(root,textvariable=state,bg='#171827',fg='#88e9c2',wraplength=500).pack(pady=6)
devices={f"{i}  •  {d['name']}":i for i,d in enumerate(sd.query_devices()) if d['hostapi']==0 and d['max_input_channels'] and i!=0}
mic=ttk.Combobox(root,values=list(devices),state='readonly',width=42);mic.pack(pady=5)
if devices:mic.current(next((i for i,x in enumerate(devices.values()) if x==sd.default.device[0]),0))
meter=ttk.Progressbar(root,length=385,maximum=100);meter.pack(pady=6)
row=tk.Frame(root,bg='#171827');row.pack(pady=6)
log=tk.Text(root,wrap='word',height=7,bg='#25283b',fg='white',padx=12,pady=10,font=('Segoe UI',11),relief='flat',state='disabled')
log.pack(fill='both',expand=True,padx=24,pady=5)
label('Nói “ngừng nghe” hoặc đóng cửa sổ để tắt mic.','#bab9d2',10)
screen=tk.BooleanVar(value=False)
def permission():
    if proc:start()
tk.Checkbutton(root,text='Cho xem màn hình chính khi tôi nói “nhìn màn hình”',command=permission,variable=screen,bg='#171827',fg='white',selectcolor='#282c40',activebackground='#171827',activeforeground='white').pack(before=log)
events=queue.Queue();proc=None
def status(text):
    state.set(text)
    (home/'handsfree-status.txt').write_text(text,encoding='utf8')
def stop(reason='Đã tắt mic'):
    global proc
    old=proc;proc=None
    if old and old.poll() is None:old.terminate();old.wait(timeout=3)
    meter['value']=0;button.config(text='Bật mic');status(reason)
def start():
    global proc
    if not devices:return status('Không tìm thấy mic')
    if proc:stop()
    status('Đang khởi động…')
    proc=subprocess.Popen([str(sweet_python) if sweet_enabled else sys.executable,'-X','utf8','listen.py',str(devices[mic.get()]),*(['--sweet'] if sweet_enabled else []),*(['--screen'] if screen.get() else [])],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    def worker(p):
        for line in p.stdout:
            if line.startswith(b'['):
                try:events.put((p,*json.loads(line)))
                except ValueError:pass
        events.put((p,'error','Đã dừng. Kiểm tra mic và mô hình Whisper.'))
    threading.Thread(target=worker,args=(proc,),daemon=True).start()
    button.config(text='Tắt mic')
def update():
    while not events.empty():
        p,k,x=events.get()
        if p!=proc:continue
        if k=='state':status(x)
        elif k=='level':meter['value']=x
        elif k in ('stop','error'):stop(x)
        else:
            log.config(state='normal');log.insert('end',('Bạn' if k=='heard' else 'Cecilia')+'  •  '+x+'\n\n');log.see('end');log.config(state='disabled')
    root.after(65,update)
button=ttk.Button(row,text='Bật mic',command=lambda:stop() if proc else start());button.pack(side='left',padx=5)
ttk.Button(row,text='Ngắt lời và nghe lại',command=start).pack(side='left',padx=5)
mic.bind('<<ComboboxSelected>>',lambda e:start() if proc else None)
root.protocol('WM_DELETE_WINDOW',lambda:(stop(),root.destroy()))
if __name__=='__main__':root.after(250,start)
update();root.mainloop() if __name__=='__main__' else None

