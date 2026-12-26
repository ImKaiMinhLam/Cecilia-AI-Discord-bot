"""Windows notification area and one running Studio per desktop."""
import ctypes, queue, os
from pathlib import Path
from tkinter import filedialog,messagebox
from PIL import Image,ImageDraw
import pystray

music=Path(__file__).resolve().parent/'Music'
def library():
    music.mkdir(exist_ok=True)
    os.startfile(music)

def add_songs(parent):
    paths=filedialog.askopenfilenames(parent=parent,title='Chọn bài để phát trên Discord',filetypes=[('Nhạc','*.mp3 *.m4a *.wav *.ogg *.opus *.flac')])
    if not paths:return
    music.mkdir(exist_ok=True)
    added=0
    for path in map(Path,paths):
        if path.suffix.lower() not in {'.mp3','.m4a','.wav','.ogg','.opus','.flac'}:continue
        try:
            if path.stat().st_size>33554432:continue
            data=path.read_bytes()
            with (music/path.name).open('xb') as f:f.write(data)
            added+=1
        except OSError:continue
    messagebox.showinfo('Nhạc của Cecilia',f'Đã thêm {added}/{len(paths)} bài. Bỏ qua tệp trùng, không đọc được hoặc quá 32 MB.\nVào kênh thoại rồi dùng /play bai: tên bài.',parent=parent)

kernel=ctypes.WinDLL('kernel32',use_last_error=True)
kernel.CreateEventW.restype=ctypes.c_void_p
kernel.CreateEventW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_wchar_p]
kernel.SetEvent.argtypes=[ctypes.c_void_p]
kernel.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint]
def claim():
    event=kernel.CreateEventW(None,False,False,r'Local\CeciliaStudioShowV1')
    if not event:raise ctypes.WinError(ctypes.get_last_error())
    if ctypes.get_last_error()==183:
        kernel.SetEvent(event)
        raise SystemExit
    return event

def install(root,event,shutdown,show=None,hide=None):
    pending=queue.Queue()
    def restore():
        root.deiconify();root.lift();root.focus_force()
    show=show or restore
    image=Image.new('RGBA',(64,64))
    draw=ImageDraw.Draw(image)
    draw.ellipse((1,1,62,62),fill='#27213f')
    draw.arc((13,12,51,52),43,317,fill='#d1bbff',width=8)
    draw.ellipse((45,43,60,58),fill='#72ebc5')
    def item(name,fn,default=False):
        return pystray.MenuItem(name,lambda:pending.put(fn),default=default)
    def import_music():
        show()
        root.after(180,lambda:add_songs(root))
    def close():
        icon.stop()
        shutdown()
    def background():
        if not icon.visible:return root.iconify()
        (hide or root.withdraw)()
    icon=pystray.Icon('CeciliaStudio',image,'Cecilia Studio',pystray.Menu(
        item('Mở Cecilia',show,True),item('Chạy nền',background),
        item('Thêm bài hát…',import_music),item('Mở thư mục nhạc',library),
        pystray.Menu.SEPARATOR,item('Thoát hẳn Cecilia',close)))
    def poll():
        if kernel.WaitForSingleObject(event,0)==0:show()
        while not pending.empty():
            fn=pending.get_nowait()
            fn()
            if fn is close:return
        root.after(150,poll)
    root.protocol('WM_DELETE_WINDOW',background)
    icon.run_detached()
    root.after(150,poll)
    return icon,background,close
