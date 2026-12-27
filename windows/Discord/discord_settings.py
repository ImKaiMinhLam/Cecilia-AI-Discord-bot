"""Opt-in per-user Discord credentials and Windows sign-in startup."""
import os
import subprocess
import tempfile
import winreg
from pathlib import Path

import win32crypt

BASE = Path(__file__).resolve().parent
SECRET = Path(os.environ["LOCALAPPDATA"]) / "CeciliaStudio" / "discord.dpapi"
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE = "CeciliaStudioDiscord"


def save_token(token):
    if not token.strip():
        raise ValueError("Empty token")
    encrypted = win32crypt.CryptProtectData(token.strip().encode(), "Cecilia Studio", None, None, None, 1)
    SECRET.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=SECRET.parent, delete=False) as tmp:
        tmp.write(encrypted)
    try:
        os.replace(tmp.name, SECRET)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def read_token():
    if not SECRET.is_file():
        return ""
    return win32crypt.CryptUnprotectData(SECRET.read_bytes(), None, None, None, 1)[1].decode()


def automatic():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
            return bool(winreg.QueryValueEx(key, VALUE)[0])
    except FileNotFoundError:
        return False


def set_automatic(enabled):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            if not SECRET.is_file():
                raise ValueError("Missing saved token")
            command = subprocess.list2cmdline([str(BASE / ".venv/Scripts/pythonw.exe"),
                                              str(BASE / "studio.pyw"), "--discord", "--background"])
            winreg.SetValueEx(key, VALUE, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, VALUE)
            except FileNotFoundError:
                pass


def settings(parent=None):
    import tkinter as tk
    from tkinter import ttk
    window = tk.Toplevel(parent) if parent else tk.Tk()
    window.title("Cecilia Studio • Chạy nền Discord")
    window.option_add("*Font", "{Segoe UI} 11")
    page = ttk.Frame(window, padding=22)
    page.pack(fill="both", expand=True)
    ttk.Label(page, text="Kết nối Discord tự động", font=("Segoe UI",16,"bold")).pack(anchor="w")
    ttk.Label(page, text="Token được mã hóa theo tài khoản Windows trên máy này.\nBạn có thể xóa token đã lưu bất cứ lúc nào.", justify="left").pack(anchor="w",pady=10)
    field=ttk.Entry(page,show="●",width=48)
    field.pack(fill="x",ipady=5)
    auto=tk.BooleanVar(value=automatic())
    ttk.Checkbutton(page,variable=auto,text="Chạy nền và kết nối khi đăng nhập Windows").pack(anchor="w",pady=12)
    status=tk.StringVar(value="Đã lưu token. Để trống nếu không đổi." if SECRET.is_file() else "Nhập Bot Token để lưu trên máy.")
    ttk.Label(page,textvariable=status,wraplength=460,foreground="#553984").pack(anchor="w")
    row=ttk.Frame(page)
    row.pack(pady=(16,0))
    def apply():
        try:
            if field.get().strip():
                save_token(field.get())
                field.delete(0,"end")
            if not read_token():
                status.set("Cần nhập Bot Token trước khi lưu.")
                return
            set_automatic(auto.get())
            status.set("Đã lưu • Tự kết nối khi đăng nhập Windows." if auto.get() else "Đã lưu • Tự khởi động cùng Windows đang tắt.")
        except Exception:
            status.set("Không lưu được cài đặt. Kiểm tra quyền của tài khoản Windows.")
    def forget():
        try:
            set_automatic(False)
            SECRET.unlink(missing_ok=True)
            auto.set(False)
            field.delete(0,"end")
            status.set("Đã xóa token và tắt tự khởi động. Phiên hiện tại vẫn chạy.")
        except OSError:
            status.set("Không xóa được cài đặt. Hãy kiểm tra lại.")
    ttk.Button(row,text="Lưu trên máy",command=apply).pack(side="left",padx=4)
    ttk.Button(row,text="Xóa token đã lưu",command=forget).pack(side="left",padx=4)
    ttk.Button(row,text="Đóng",command=window.destroy).pack(side="left",padx=4)
    field.focus_set()
    if parent is None:
        window.mainloop()


if __name__ == "__main__":
    settings()
