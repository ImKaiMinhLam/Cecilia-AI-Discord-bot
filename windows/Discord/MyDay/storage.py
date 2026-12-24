import sqlite3,json
from core import HOME
class Local:
    def connect(self):
        db=sqlite3.connect(HOME/'desktop.sqlite',timeout=8)
        db.execute('CREATE TABLE IF NOT EXISTS planner (id INTEGER PRIMARY KEY,data TEXT)')
        db.execute('INSERT OR IGNORE INTO planner VALUES (1,?)',(json.dumps(dict(tasks=[],schoolCheck=False,notes=[],meals=[],focusLogs=[])),))
        db.commit()
        return db
    def read(self):
        with self.connect() as db:
            return {'state':json.loads(db.execute('SELECT data FROM planner WHERE id=1').fetchone()[0])}
    def transaction(self,operation):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            state=json.loads(db.execute('SELECT data FROM planner WHERE id=1').fetchone()[0])
            result=operation(state)
            db.execute('UPDATE planner SET data=? WHERE id=1',(json.dumps(state,ensure_ascii=False),))
            return result

# Both desktop and Discord use the same per-user selection.
from core import Cloud
import ctypes,os,tempfile
from ctypes import wintypes
CHOICE=HOME/'calendar.dpapi'
class Blob(ctypes.Structure):
    _fields_=[('size',wintypes.DWORD),('data',ctypes.c_void_p)]
def protect(data,decode=False):
    buf=ctypes.create_string_buffer(data)
    src=Blob(len(data),ctypes.addressof(buf));out=Blob()
    dll=ctypes.windll.crypt32
    fn=dll.CryptUnprotectData if decode else dll.CryptProtectData
    if not fn(ctypes.byref(src),None,None,None,None,1,ctypes.byref(out)):
        raise RuntimeError('Windows không mở được mã MyDay. Hãy chọn lại nguồn lịch.')
    try:return ctypes.string_at(out.data,out.size)
    finally:ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(out.data))
def select(store):
    if isinstance(store,Local):
        CHOICE.unlink(missing_ok=True)
    else:
        data=protect(store.code.encode())
        with tempfile.NamedTemporaryFile(dir=HOME,delete=False) as f:f.write(data)
        os.replace(f.name,CHOICE)
def shared():
    try:data=CHOICE.read_bytes()
    except FileNotFoundError:return Local()
    return Cloud(protect(data,True).decode())
def stamp():
    path=CHOICE if CHOICE.exists() else HOME/'desktop.sqlite'
    try:return (path.name,path.stat().st_mtime_ns)
    except FileNotFoundError:return (path.name,0)
