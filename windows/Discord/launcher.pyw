from scroll_ui import viewport
import discord_settings as settings
import os,subprocess,webbrowser,tkinter as tk
from tkinter import ttk
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
root=globals().get('host') or tk.Tk()
root.title("Cecilia  •  Discord + MyDay  |  Cập nhật lệnh")
root.title('Cecilia • Discord + Voice Python')
root.geometry("760x650")
root.minsize(580,260)
page=viewport(root,490,root["bg"])
root.option_add("*Font","{Segoe UI} 11")
def label(t):
    tk.Label(page,text=t).pack(pady=5)
tk.Label(page,text="Cecilia • Nhạc và trò chuyện",font=("Segoe UI",19,"bold"),fg="#582697").pack(pady=10)
label("Nhập Bot Token hoặc để trống để dùng token đã lưu.")
entry=ttk.Entry(page,show="●",width=48)
entry.pack(pady=6)
ttk.Button(page,text="Lưu token và chạy nền…",command=lambda:settings.settings(root)).pack()
label("Discord User ID của bạn (không phải ID bot)")
owner=ttk.Entry(page,width=48)
owner.pack(pady=4)
profile=Path(os.environ['APPDATA'])/'CeciliaMyDay'
profile.mkdir(parents=True,exist_ok=True)
idfile=profile/'discord-owner.txt'
if idfile.is_file():owner.insert(0,idfile.read_text().strip())
label("Dùng chung lịch với app MyDay trên máy này. Không cần mã đồng bộ.")
label("ID được nhớ trên máy. Để trống nếu chỉ muốn chat.")
cloud=tk.StringVar(value="MyDay chưa kết nối")
tk.Label(page,textvariable=cloud,fg="#245786",wraplength=540).pack(pady=5)
app_id=tk.StringVar()
commands=tk.StringVar(value="Lệnh Discord sẽ đăng ký sau khi kết nối")
tk.Label(page,textvariable=commands,fg="#582697").pack(pady=4)
voice=tk.StringVar(value='Voice Python • Chờ đăng nhập')
ttk.Label(page,textvariable=voice,wraplength=540).pack()
status=tk.StringVar(value="Đang chờ Bot Token")
proc=None
retry=None
attempts=0
def stop():
    global proc,retry
    if retry is not None:
        root.after_cancel(retry)
        retry=None
    if proc and proc.poll() is None: proc.terminate()
    proc=None
    voice.set("Voice Python • Đã dừng")
    btn.configure(text="Kết nối Discord")
    cloud.set("MyDay đã dừng")
    commands.set('Đã dừng đăng ký lệnh')
    status.set("Đã dừng")
def check(child,saved):
    global retry,attempts
    if child is not proc:return
    code=child.poll()
    if code is None:
        root.after(1000,check,child,saved)
        return
    stop()
    if code==42:
        status.set("Discord từ chối token. Hãy cập nhật token đã lưu.")
    elif saved and settings.SECRET.is_file():
        delay=min(300,10*2**min(attempts,5))
        attempts+=1
        status.set(f"Mất kết nối. Thử lại sau {delay} giây.")
        btn.configure(text="Hủy kết nối lại")
        retry=root.after(delay*1000,reconnect)
    else:
        status.set("Không kết nối được. Kiểm tra token và mạng.")

def reconnect():
    global retry
    retry=None
    btn.configure(text="Kết nối Discord")
    if not proc and settings.SECRET.is_file():start(automatic=True)

def online(child,line):
    global attempts
    if proc is child:
        attempts=0
        status.set(line)

def start(automatic=False):
    global proc
    if proc or retry is not None:return stop()
    token="" if automatic else entry.get().strip()
    saved=not token
    if saved:
        try:token=settings.read_token()
        except Exception:
            status.set("Không đọc được token đã lưu. Vui lòng lưu lại.")
            return
    if not token:
        status.set("Nhập token hoặc chọn Lưu token và chạy nền.")
        return
    commands.set("Đang chờ Discord đăng ký lệnh…")
    uid=owner.get().strip()
    if uid and not (uid.isascii() and uid.isdigit() and 17<=len(uid)<=20):
        cloud.set("Cần Discord User ID cá nhân gồm 17–20 chữ số.");return
    idfile.write_text(uid)
    cloud.set("Đang chờ lịch chung…" if uid else "MyDay đang tắt")
    entry.delete(0,"end")
    voice.set("Đang kết nối voice Python…")
    proc=subprocess.Popen([str(Path("node-v26.15.1-win-x64/node.exe")) if Path("node-v26.15.1-win-x64/node.exe").exists() else "node","bot.js"],env=dict(os.environ,CECILIA_BOT_TOKEN=token,DISCORD_OWNER_ID=uid,CECILIA_SYNC_PIPE="1",CECILIA_PYTHON_VOICE="1"),creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    btn.configure(text="Dừng bot")
    status.set("Đang kết nối…")
    import threading
    def read(p):
        for raw in p.stdout:
            line=raw.decode(errors="replace").strip()
            if p is not proc:break
            if line.startswith("Online:"):root.after(0,online,p,line)
            elif line.startswith("Python:"):root.after(0,voice.set,line)
            elif line.startswith("AppID:"):root.after(0,app_id.set,line[7:].strip())
            elif line.startswith("Lệnh Discord:"):root.after(0,commands.set,line)
            elif line.startswith("MyDay:"):root.after(0,cloud.set,line)
    threading.Thread(target=read,args=(proc,),daemon=True).start()
    check(proc,saved)
btn=ttk.Button(page,text="Kết nối Discord",command=start)
btn.pack(pady=5)
import tray,music_folder
tools=ttk.Frame(page);tools.pack(pady=4)
ttk.Button(tools,text='Thêm bài hát',command=lambda:tray.add_songs(root)).pack(side='left',padx=4)
ttk.Button(tools,text='Thư mục nhạc',command=tray.library).pack(side='left',padx=4)
folders=ttk.Frame(page);folders.pack(pady=4)
ttk.Button(folders,text='Liên kết thư viện',command=lambda:music_folder.select(root)).pack(side='left',padx=4)
ttk.Button(folders,text='Ngắt liên kết',command=lambda:music_folder.unlink(root)).pack(side='left',padx=4)
label('Dùng /play tên bài hoặc nhắn “phát bài …” trong DM.')
if __name__=='__main__':label('Bấm X để chạy nền. Nhấp phải biểu tượng Cecilia để thoát.')

ttk.Button(page,text="Điều khiển VTube Studio",command=lambda:root.navigate('VTuber') if hasattr(root,'navigate') else os.startfile('Cecilia-VTube.cmd')).pack(pady=3)
def update_commands():
    if not proc or proc.poll()!=None:
        commands.set("Kết nối bot trước để cập nhật lệnh.")
        return
    commands.set("Đang kiểm tra lệnh trên Discord…")
    try:
        proc.stdin.write(b"sync\n")
        proc.stdin.flush()
    except OSError:commands.set("Kết nối lại bot để cập nhật lệnh.")
ttk.Button(page,text="Cập nhật lệnh Discord",command=update_commands).pack(pady=3)
tk.Label(page,textvariable=status,fg="#582697").pack(pady=6)
def install_user():
    if not app_id.get().isdigit():return commands.set("Kết nối Cecilia trước nhé.")
    if 'Có User Install' not in commands.get():
        webbrowser.open('https://discord.com/developers/applications/'+app_id.get()+'/installation')
    else:webbrowser.open('https://discord.com/oauth2/authorize?client_id='+app_id.get()+'&integration_type=1&scope=applications.commands')
ttk.Button(page,text="Cài lệnh cho tài khoản Discord",command=install_user).pack(pady=4)
ttk.Button(page,text="Mở Discord Developer Portal",command=lambda:webbrowser.open("https://discord.com/developers/applications")).pack()
label("/ask  •  /add calendar  •  /calendar  •  /play  •  /queue  •  /loop  •  /timer")
root.protocol("WM_DELETE_WINDOW",lambda:(stop(),root.destroy()))
if __name__=='__main__':
    tray_controls=tray.install(root,tray.claim(),lambda:(stop(),root.destroy()))
entry.bind("<Return>",lambda event: owner.focus())
owner.bind("<Return>",lambda event: start() if not proc else None)
entry.focus()
root.mainloop() if __name__=='__main__' else None












