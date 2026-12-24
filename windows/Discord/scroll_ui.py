import tkinter as tk
from tkinter import ttk

def viewport(root,minimum,background):
    shell=tk.Frame(root,bg=background)
    shell.pack(fill='both',expand=True)
    shell.rowconfigure(0,weight=1);shell.columnconfigure(0,weight=1)
    canvas=tk.Canvas(shell,highlightthickness=0,bd=0,bg=background)
    canvas.grid(row=0,column=0,sticky='nsew')
    bar=ttk.Scrollbar(shell,orient='vertical',command=canvas.yview)
    bar.grid(row=0,column=1,sticky='ns')
    canvas.configure(yscrollcommand=bar.set)
    content=tk.Frame(canvas,bg=background)
    item=canvas.create_window(0,0,anchor='nw',window=content)
    def resize(event=None):
        w=canvas.winfo_width();h=canvas.winfo_height()
        height=max(h,minimum,content.winfo_reqheight())
        canvas.itemconfigure(item,width=w,height=height)
        canvas.configure(scrollregion=(0,0,w,height))
        if h<height:bar.grid()
        else:bar.grid_remove();canvas.yview_moveto(0)
    canvas.bind('<Configure>',resize);content.bind('<Configure>',resize)
    def wheel(e):
        if not e.delta or (e.widget!=root and not str(e.widget).startswith(str(root).rstrip('.')+'.')):return
        target=e.widget
        steps=(-1 if e.delta>0 else 1)*max(1,abs(e.delta)//120)
        while target!=root:
            view=getattr(target,'wheelview',None)
            if view is not None:
                a,b=view.yview()
                if (steps<0 and a>0) or (steps>0 and b<1):
                    view.yview_scroll(steps*3,'units')
                    return 'break'
                break
            target=target.master
        if canvas.yview()!=(0.0,1.0):
            canvas.yview_scroll(steps*10,'units')
        return 'break'
    root.winfo_toplevel().bind('<MouseWheel>',wheel,add='+')
    content.canvas=canvas
    content.wheel=wheel
    return content

