import sys,os,json,base64,threading,subprocess,runpy,urllib.request,time,re
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
HERE=Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0,str(HERE.parent/'MyDay'))
from app import App,frame,btn,label,BG,P,A,M,FG,BOX,GREEN
import preferences as pref
from media import prepare
import vision
if __name__=='__main__':
    import tray
    tray_event=tray.claim()
root=tk.Tk();root.title('Cecilia Studio');root.geometry('1220x835');root.minsize(1000,660);root.configure(bg=BG)
root.option_add('*Font','{Segoe UI} 10')
tabs=frame(root,BG);tabs.pack(fill='x',padx=20,pady=(12,8))
label(tabs,'Cecilia',20,A,True).pack(side='left',padx=(0,16))
body=frame(root,BG);body.pack(fill='both',expand=True)
names=['Trò chuyện','MyDay','Discord','Rảnh tay','Giọng nói','VTuber','Xưng hô']
views={};buttons={};services={};history=[];pending=False;photo=None;preview=None
class Page(tk.Frame):
    def title(self,*args):pass
    def geometry(self,*args):pass
    def minsize(self,*args):pass
    def protocol(self,_,callback):self.cleanup=callback
    def navigate(self,name):show(name)
def show(name):
    if name not in views:
        if name=='MyDay':page=App(body)
        else:
            page=Page(body)
            module={'Discord':'launcher','Rảnh tay':'handsfree','Giọng nói':'voice','VTuber':'avatar'}[name]
            services[name]=runpy.run_path(str(HERE/(module+'.pyw')),init_globals={'host':page})
        views[name]=page
    for key,page in views.items():page.pack_forget()
    views[name].pack(fill='both',expand=True)
    for key,b in buttons.items():b.config(bg=A if key==name else BOX,fg=BG if key==name else FG)
    if name=='Trò chuyện':box.focus_set()
    if __name__=='__main__' and name=='Rảnh tay' and not services[name]['start'].__globals__['proc'] and not getattr(views[name],'opened',False):
        views[name].opened=True;services[name]['start']()
    if __name__=='__main__' and name=='VTuber' and not getattr(views[name],'opened',False):
        views[name].opened=True;services[name]['start']()
for name in names:
    buttons[name]=btn(tabs,name,lambda n=name:show(n));buttons[name].pack(side='left',padx=3)
def shutdown():
    if preview and preview.poll() is None:preview.terminate()
    for n in services:
        if n=='VTuber' and not getattr(views[n],'opened',False):continue
        try:views[n].cleanup()
        except Exception:pass
    root.destroy()
root.protocol('WM_DELETE_WINDOW',shutdown)
chat=views[names[0]]=frame(body,BG)
panel=frame(chat);panel.pack(fill='both',expand=True,padx=22,pady=(6,20))
head=frame(panel);head.pack(fill='x',padx=20,pady=14)
label(head,'Trò chuyện với Cecilia',16,FG,True).pack(side='left')
label(head,'Qwen 3.5  •  Trên máy',10,GREEN).pack(side='right')
log=tk.Text(panel,wrap='word',relief='flat',bg=P,fg=FG,font=('Segoe UI',12),padx=18,pady=14,state='disabled',height=5)
log.tag_config('Cecilia',foreground=A,font=('Segoe UI',11,'bold'));log.tag_config('Bạn',foreground=GREEN,font=('Segoe UI',11,'bold'))
def say(who,text):
    log.config(state='normal');log.insert('end',who+'\n',who);log.insert('end',text+'\n\n');log.config(state='disabled');log.see('end')
bar=frame(panel);bar.pack(side='bottom',fill='x',padx=20,pady=14)
box=tk.Text(panel,bg=BOX,fg=FG,insertbackground=FG,relief='flat',height=3,font=('Segoe UI',11),padx=12,pady=9)
box.pack(side='bottom',fill='x',padx=20)
sb=ttk.Scrollbar(panel,command=log.yview);log.config(yscrollcommand=sb.set);sb.pack(side='right',fill='y');log.pack(fill='both',expand=True)
def attach():
    global photo
    if photo:photo=None;pic.config(text='Chọn ảnh');return
    f=filedialog.askopenfilename(filetypes=[('Ảnh','*.png *.jpg *.jpeg *.webp *.gif *.bmp')])
    if f:
        if Path(f).stat().st_size>10485760:return messagebox.showwarning('Ảnh','Tối đa 10 MB.')
        photo=f;pic.config(text='Bỏ ảnh • '+Path(f).name[:18])
def reset():
    if pending:return
    history.clear();log.config(state='normal');log.delete('1.0','end');log.config(state='disabled')
    me,you=pref.pair('chat');say('Cecilia',f'Chào {you}! Hôm nay {you} muốn trò chuyện với {me} về điều gì?')
def ask(q,f,screen=None):
    if screen:return vision.describe(screen,q,pref.instruction('chat'))
    prepared=prepare({'q':q,'local':base64.b64encode(Path(f).read_bytes()).decode() if f else ''})
    if prepared['note'] and not (prepared['images'] or prepared['extra']):raise ValueError(prepared['note'])
    persona=(HERE.parent/'Cecilia.txt').read_text('utf-8-sig')
    payload=dict(model='qwen3.5:4b',stream=False,think=False,options=dict(temperature=.3,num_ctx=8192),messages=[dict(role='system',content=persona.split('Ví dụ phong cách')[0]+pref.instruction('chat')),*history[-16:],dict(role='user',content=q+prepared['extra'],images=prepared['images'])])
    req=urllib.request.Request('http://127.0.0.1:11434/api/chat',json.dumps(payload).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=180) as res:return json.load(res)['message']['content'].strip()
def send(event=None,screen=None):
    global photo,pending
    if pending:return 'break'
    q=box.get('1.0','end').strip() or ('Màn hình đang hiện gì?' if screen else '') or ('Mô tả ảnh này.' if photo else '')
    if not q:return 'break'
    f=photo;photo=None;pic.config(text='Chọn ảnh');box.delete('1.0','end');say('Bạn',q+('  [Màn hình]' if screen else '  [Ảnh]' if f else ''))
    pending=True;submit.config(text='Đang trả lời…')
    def done(answer,error):
        global pending
        pending=False;submit.config(text='Gửi')
        if error:
            say('Cecilia',error);return
        history.extend([dict(role='user',content=q),dict(role='assistant',content=answer)]);del history[:-16]
        say('Cecilia',answer)
        if aloud.get():speak(answer)
    def worker():
        try:root.after(0,done,ask(q,f,screen),None)
        except ValueError as e:root.after(0,done,None,str(e))
        except Exception:root.after(0,done,None,'Kiểm tra Ollama và mô hình qwen3.5:4b rồi thử lại nhé.')
    threading.Thread(target=worker,daemon=True).start()
    return 'break'
def see():
    if pending:return
    if photo:return messagebox.showinfo('Cecilia','Hãy bỏ ảnh đính kèm trước khi xem màn hình.')
    def snap():
        try:img=vision.capture()
        except Exception:
            root.deiconify();messagebox.showerror('Cecilia','Không chụp được màn hình chính.');return
        root.deiconify();send(screen=img)
    root.withdraw();root.after(650,snap)
btn(bar,'Xem màn hình',see).pack(side='left',padx=(0,8))
pic=btn(bar,'Chọn ảnh',attach);pic.pack(side='left')
btn(bar,'Chat mới',reset).pack(side='left',padx=8)
def emojis():
    menu=tk.Menu(root,tearoff=0,font=('Segoe UI Emoji',14))
    for x in '😊 💜 😍 🤔 😂 🥰 👋 ✨'.split():menu.add_command(label=x,command=lambda k=x:box.insert('insert',k))
    menu.tk_popup(root.winfo_pointerx(),root.winfo_pointery())
btn(bar,'Emoji',emojis).pack(side='left')
aloud=tk.BooleanVar()
tk.Checkbutton(bar,text='Đọc câu trả lời',variable=aloud,bg=P,fg=FG,selectcolor=BOX,activebackground=P,activeforeground=FG).pack(side='left',padx=14)
submit=btn(bar,'Gửi',send,True);submit.pack(side='right')
box.bind('<Return>',send);box.bind('<Shift-Return>',lambda e:None)
config=views['Xưng hô']=frame(body,BG)
left=frame(config);left.pack(side='left',fill='both',expand=True,padx=(22,8),pady=14)
right=frame(config);right.pack(side='right',fill='both',expand=True,padx=(8,22),pady=14)
label(left,'Cách xưng hô',18,FG,True).pack(anchor='w',padx=22,pady=(20,5))
label(left,'Chọn trong danh sách hoặc nhập tên riêng.',10,M).pack(anchor='w',padx=22)
grid=frame(left);grid.pack(padx=20,pady=20,anchor='w')
for i,k in enumerate(['Ngữ cảnh','Cecilia xưng','Gọi bạn là']):label(grid,k,10,A,True).grid(row=0,column=i,sticky='w',padx=6,pady=8)
rows={}
for i,(key,title) in enumerate(zip(pref.DEFAULT,['Trò chuyện','DM của Kai','Kai trên server','Giọng nói','MyDay']),1):
    label(grid,title).grid(row=i,column=0,sticky='w',padx=6,pady=12)
    rows[key]=[]
    for j,v in enumerate(pref.pair(key)):
        combo=ttk.Combobox(grid,values=['con','em','mình','tớ','chị','Cecilia','tôi'] if not j else ['ma ma','anh','bạn','cậu','chị','Kai','anh Kai','em'],width=13)
        combo.set(v);combo.grid(row=i,column=j+1,padx=6,ipady=4);rows[key].append(combo)
def uniform():
    for a,b in rows.values():a.set(rows['chat'][0].get());b.set(rows['chat'][1].get())
btn(left,'Dùng dòng đầu cho tất cả',uniform).pack(anchor='w',padx=24)
label(right,'Giọng Cecilia',18,FG,True).pack(anchor='w',padx=22,pady=(20,5))
label(right,'Hội thoại trực tiếp • Giọng trên máy',10,M).pack(anchor='w',padx=22,pady=(0,12))
cfg=pref.prefs();tone=tk.StringVar(value='sweet' if cfg.get('voice')=='fish' else cfg.get('voice','bright'));rate=tk.DoubleVar(value=cfg.get('speed',1))
for key,title in [('bright','Trong trẻo  •  Giọng sáng, cao nhẹ'),('sweet','Dễ thương  •  VIVOS nữ, cao hơn'),('soft','Dịu dàng  •  VIVOS nữ tự nhiên'),('classic','Nguyên bản  •  VAIS')]:
    tk.Radiobutton(right,text=title,variable=tone,value=key,bg=P,fg=FG,selectcolor=BOX,activeforeground=A,activebackground=P).pack(anchor='w',padx=20,pady=3)
label(right,'Tốc độ đọc',10,M).pack(anchor='w',padx=22,pady=(12,0))
tk.Scale(right,from_=.8,to=1.25,resolution=.05,orient='horizontal',length=290,variable=rate,fg=FG,bg=P,troughcolor=BOX,highlightthickness=0).pack(anchor='w',padx=22)
def speak(text,sample=False):
    global preview
    if preview and preview.poll() is None:preview.terminate()
    preview=subprocess.Popen([sys.executable,'-X','utf8','speaker.py'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    job=dict(mode='read',volume=55,text=text[:650])
    if sample:job.update(voice=tone.get(),speed=rate.get(),preview=True)
    preview.stdin.write(json.dumps(job).encode());preview.stdin.close()
def greeting():
    import winsound
    path=HERE.parent/'Cecilia-Sweet.wav'
    if not path.exists():return messagebox.showinfo('Cecilia Sweet','Chưa có tệp lời chào riêng trên máy.')
    winsound.PlaySound(str(path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)

if (HERE.parent/'Cecilia-Sweet.wav').exists():
    btn(left,'Nghe lời chào • Cecilia Sweet',greeting,True).pack(anchor='w',padx=24,pady=12)

def preview_status(proc):
    if proc is not preview:return
    if proc.poll() is None:root.after(400,preview_status,proc)
    elif proc.returncode:notice.config(text='Không đọc được. Kiểm tra giọng trên máy.')
    else:notice.config(text='Đã nghe thử. Nhấn Lưu thay đổi để áp dụng.')

def sample():
    notice.config(text='Đang chuẩn bị giọng…')
    me,you=[x.get() for x in rows['voice']]
    speak(f'Chào {you}, {me} là Cecilia. Hôm nay {you} có vui không?',True)
    preview_status(preview)
notice=label(right,'',10,GREEN,wraplength=345)
def save():
    try:pref.save({k:[c.get().strip() for c in v] for k,v in rows.items()},tone.get(),rate.get())
    except ValueError as e:return messagebox.showerror('Xưng hô',str(e))
    notice.config(text='Đã lưu. Áp dụng từ câu trả lời tiếp theo.')
actions=frame(right);actions.pack(anchor='w',padx=22,pady=18)
btn(actions,'Nghe thử',sample).pack(side='left')
btn(actions,'Lưu thay đổi',save,True).pack(side='left',padx=12)
notice.pack(anchor='w',padx=22)
reset();show('Trò chuyện')
if __name__=='__main__':
    tray_icon,background,quit_all=tray.install(root,tray_event,shutdown)
    btn(tabs,'Chạy nền',background).pack(side='right')
    def mic_state():
        service=services.get('Rảnh tay')
        proc=service and service['start'].__globals__['proc']
        root.title('Cecilia Studio'+('   •   Mic bật' if proc and proc.poll() is None else ''))
        tray_icon.title=root.title()
        root.after(800,mic_state)
    mic_state()
    if '--avatar' in sys.argv:show('VTuber')
    if '--mic' in sys.argv:show('Rảnh tay')
    if '--discord' in sys.argv:show('Discord')
    if '--background' in sys.argv and '--discord' in sys.argv:
        import discord_settings
        if discord_settings.automatic() and discord_settings.SECRET.is_file():
            root.after(100,lambda:services['Discord']['start'](automatic=True))
            root.after(700,background)
    if '--settings' in sys.argv:show('Xưng hô')
    root.mainloop()
