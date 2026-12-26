"""Select an authorized local or synchronized folder for the Discord music player."""
import os,json
from pathlib import Path
from tkinter import Tk,filedialog,messagebox
config=Path(os.environ['APPDATA'])/'CeciliaMyDay'/'music-folder.json'
def select(root):
    folder=filedialog.askdirectory(parent=root,title='Chọn thư mục nhạc được phép phát (kể cả thư mục đồng bộ)')
    if not folder:return
    path=Path(folder).resolve()
    if not path.is_dir() or path==path.parent or path==Path.home():
        messagebox.showerror('Cecilia','Chọn một thư mục riêng cho nhạc.',parent=root)
        return
    if not messagebox.askokcancel('Liên kết nhạc',f'Cho phép chủ bot tìm và phát các bài trong thư mục này và thư mục con trên Discord?\n{path}',parent=root):return
    config.parent.mkdir(exist_ok=True,parents=True)
    tmp=config.with_suffix('.tmp')
    tmp.write_text(json.dumps(str(path)),'utf8');tmp.replace(config)
    messagebox.showinfo('Cecilia','Đã liên kết. Dùng /play bai: tên bài trong Discord.',parent=root)
def unlink(root):
    config.unlink(missing_ok=True)
    messagebox.showinfo('Cecilia','Đã ngắt liên kết. Tệp gốc vẫn ở trên máy.',parent=root)
if __name__=='__main__':
    root=Tk();root.withdraw();select(root);root.destroy()
