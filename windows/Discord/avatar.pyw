import tkinter as tk,subprocess,os,json,time
from tkinter import ttk
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
home=Path(os.environ['APPDATA'])/'CeciliaMyDay'
home.mkdir(parents=True,exist_ok=True)
root=globals().get('host') or tk.Tk();root.title('Cecilia • VTube Studio • AI');root.geometry('590x570')
root.option_add('*Font','{Segoe UI} 11')
tk.Label(root,text='Cecilia  •  Live2D',fg='#5933aa',font=('Segoe UI',18,'bold')).pack(pady=10)
status=tk.StringVar(value='Đang kết nối…')
tk.Label(root,textvariable=status,wraplength=480).pack()
proc=None
def start():
    global proc
    if proc and proc.poll() is None:return
    proc=subprocess.Popen([str(Path('node-v26.15.1-win-x64/node.exe')) if Path('node-v26.15.1-win-x64/node.exe').exists() else 'node','vtube.js'],creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def stop():
    (home/'avatar.stop').touch()
    status.set('Đã yêu cầu dừng')
def update():
    try:
        if (home/'avatar.stop').exists():status.set('Đã dừng điều khiển')
        elif (home/'avatar.pid').exists():status.set((home/'avatar-status.txt').read_text(encoding='utf8'))
    except OSError:pass
    root.after(750,update)
def react(kind):
    (home/'avatar-event.json').write_text(json.dumps(dict(time=int(time.time()*1000),kind=kind,manual=True,levels=[])))
box=tk.Frame(root);box.pack(pady=12)
for i,(name,kind) in enumerate([('Cười','happy'),('Ngại','shy'),('Bất ngờ','surprise'),('Buồn','sad'),('Giận','angry'),('Suy nghĩ','think'),('Chào • lắc người','sway'),('Nháy mắt','wink'),('Cười lớn','laugh'),('Hồi hộp','nervous'),('Sửng sốt','shock'),('Lắc đầu','shake'),('Đứng nghỉ','idle'),('Buồn ngủ','sleepy'),('Gật đầu','nod'),('Ghi chép','write'),('Bẽn lẽn','bashful')]):
    ttk.Button(box,text=name,command=lambda k=kind:react(k)).grid(row=i//3,column=i%3,padx=3,pady=3)
manual=home/'avatar-manual'
auto=tk.BooleanVar(value=not manual.exists())
def toggle():
    if auto.get():manual.unlink(missing_ok=True)
    else:manual.touch();react('idle')
ttk.Checkbutton(root,text='Tự cử động • Chào bằng cách lắc người',variable=auto,command=toggle).pack(pady=5)
ttk.Button(root,text='Mở giọng nói Cecilia',command=lambda:root.navigate('Giọng nói') if hasattr(root,'navigate') else os.startfile('Cecilia-Voice.cmd')).pack(pady=5)
buttons=tk.Frame(root);buttons.pack()
ttk.Button(buttons,text='Bật điều khiển',command=start).pack(side='left',padx=4)
ttk.Button(buttons,text='Dừng điều khiển',command=stop).pack(side='left',padx=4)
tk.Label(root,text='Đóng cửa sổ này để trả quyền điều khiển cho VTube Studio.',wraplength=490).pack(pady=8)
root.protocol('WM_DELETE_WINDOW',lambda:(stop(),root.destroy()))
if __name__=='__main__':start()
update();root.mainloop() if __name__=='__main__' else None




