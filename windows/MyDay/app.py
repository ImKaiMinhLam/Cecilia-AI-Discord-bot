import re
from scroll_ui import viewport
import tkinter as tk
from tkinter import ttk,messagebox
import calendar,datetime as dt,threading,queue,ctypes
from core import now,task_rows,apply_actions,Cloud,due,claim
from storage import Local,shared,select,stamp
from bridge import plan
BG='#11131d';P='#1b1e2d';BOX='#282c40';FG='#f3f2fc';M='#b6bbd1';A='#bca8ff';GREEN='#82e0c1'
def label(p,text,size=10,col=FG,bold=False,**kw):
    return tk.Label(p,text=text,bg=p['bg'],fg=col,font=('Segoe UI',size,'bold' if bold else 'normal'),**kw)
def btn(p,t,cmd,primary=False):
    return tk.Button(p,text=t,command=cmd,font=('Segoe UI',10,'bold'),bg=A if primary else BOX,fg=BG if primary else FG,activebackground='#9382dc',activeforeground=BG,bd=0,padx=12,pady=7,cursor='hand2',relief='flat')
def frame(p,bg=P):return tk.Frame(p,bg=bg)
def entry(p):
    return tk.Entry(p,font=('Segoe UI',11),bg=BOX,fg=FG,insertbackground=FG,relief='flat',highlightthickness=1,highlightbackground=BOX,highlightcolor=A)
from preferences import pair
class App(tk.Frame):
    def __init__(self,master=None):
        super().__init__(master,bg=BG)
        self.configure(bg=BG)

        self.page=viewport(self,650,BG)
        self.store=None;self.source='Lịch chung';self.seen=None;self.data=None;self.day=now().date();self.mode='Ngày'
        self.jobs=queue.Queue();self.busy=False;self.hist=[];self.rows={}
        top=frame(self.page,BG);top.pack(fill='x',padx=24,pady=18)
        label(top,'MyDay',24,A,True).pack(side='left')
        label(top,'   /   Kế hoạch của Kai',12,M).pack(side='left')
        btn(top,'Nguồn lịch',self.settings).pack(side='right')
        self.status=label(top,'Đang mở lịch…',10,GREEN);self.status.pack(side='right',padx=14)
        body=frame(self.page,BG);body.pack(fill='both',expand=True,padx=22,pady=(0,22))
        right=frame(body);right.pack(side='right',fill='y',padx=(16,0));right.config(width=354);right.pack_propagate(False)
        left=frame(body);left.pack(fill='both',expand=True)
        bar=frame(left);bar.pack(fill='x',padx=16,pady=16)
        self.tabs={}
        for m in ('Ngày','Tuần','Tháng'):
            b=btn(bar,m,lambda k=m:self.change(k));b.pack(side='left',padx=2);self.tabs[m]=b
        btn(bar,'+  Thêm việc',self.edit,True).pack(side='right')
        nav=frame(left);nav.pack(fill='x',padx=18)
        self.title_day=label(nav,'',14,FG,True);self.title_day.pack(side='left')
        for t,fn in [('›',lambda:self.shift(1)),('Hôm nay',self.today),('‹',lambda:self.shift(-1))]:
            btn(nav,t,fn).pack(side='right',padx=2)
        self.count=label(left,'',10,GREEN);self.count.pack(anchor='w',padx=18,pady=(6,12))
        self.space=frame(left);self.space.pack(fill='both',expand=True,padx=16)
        style=ttk.Style(self);style.theme_use('clam')
        style.configure('Treeview',background=P,fieldbackground=P,foreground=FG,rowheight=41,borderwidth=0,font=('Segoe UI',10))
        style.configure('Treeview.Heading',background=BOX,foreground=M,borderwidth=0,padding=7,font=('Segoe UI',10,'bold'))
        style.map('Treeview',background=[('selected','#493d70')],foreground=[('selected','white')])
        self.tree=ttk.Treeview(self.space,show='headings',columns=('d','t','n','s'),selectmode='browse')
        self.scroll=ttk.Scrollbar(self.space,command=self.tree.yview);self.tree.config(yscrollcommand=self.scroll.set)
        for k,t,w in [('d','Ngày',70),('t','Giờ',68),('n','Công việc',210),('s','Trạng thái',94)]:
            self.tree.heading(k,text=t);self.tree.column(k,width=w,minwidth=55,stretch=k=='n',anchor='w' if k=='n' else 'center')
        self.tree.tag_configure('done',foreground=GREEN)
        self.tree.bind('<Double-1>',lambda e:self.selected(False))
        self.gridmonth=frame(self.space)
        self.actions=frame(left);self.actions.pack(fill='x',padx=16,pady=16)
        btn(self.actions,'Sửa việc',lambda:self.selected(False)).pack(side='left')
        btn(self.actions,'Đánh dấu xong',lambda:self.selected(True)).pack(side='left',padx=8)
        btn(self.actions,'Làm mới',self.refresh).pack(side='right')
        label(right,'Cecilia',20,A,True).pack(anchor='w',padx=20,pady=(18,0))
        label(right,'Trợ lý lịch cá nhân  •  Ollama',10,M).pack(anchor='w',padx=20,pady=(3,12))
        chat=frame(right);chat.pack(fill="both",expand=True,padx=(18,6),pady=8)
        self.log=tk.Text(chat,height=4,width=10,bg=P,fg=FG,font=('Segoe UI',11),bd=0,wrap='word',state='disabled',spacing2=3)
        self.logbar=ttk.Scrollbar(chat,orient='vertical',command=self.log.yview)
        self.log.configure(yscrollcommand=self.logbar.set)
        self.logbar.pack(side='right',fill='y');self.log.pack(fill='both',expand=True)
        chat.wheelview=self.log;self.tree.wheelview=self.tree;self.scroll.wheelview=self.tree
        for widget in (self.log,self.tree,self.logbar,self.scroll):
            widget.bind('<MouseWheel>',self.page.wheel)
        self.log.tag_configure('Cecilia',foreground=A,font=('Segoe UI',10,'bold'))
        self.log.tag_configure('Kai',foreground=GREEN,font=('Segoe UI',10,'bold'))
        self.input=entry(right);self.input.pack(fill='x',padx=18,ipady=9);self.input.bind('<Return>',lambda e:self.send())
        self.sendbtn=btn(right,'Gửi cho Cecilia',self.send,True);self.sendbtn.pack(fill='x',padx=18,pady=(10,18))
        self.greet();self.after(60,self.process);self.refresh();self.after(30000,self.poll);self.after(1200,self.watch)
    def greet(self):
        me,you=pair('myday')
        self.say('Cecilia',f'Chào {you}! {me.capitalize()} có thể sắp lịch và nhắc {you} khi đến giờ.\n\nThử nhắn “Mai 9h tập đàn trong 45 phút, nhắc trước 15 phút” nhé.')
    def say(self,who,msg):
        follow=self.log.yview()[1]>=0.995 or who=='Kai'
        self.log.config(state='normal');self.log.insert('end',who+'\n',who);self.log.insert('end',str(msg)+'\n\n');self.log.config(state='disabled')
        if follow:self.log.see('end')
    def run(self,func,callback):
        if self.busy:return False
        self.busy=True;self.status.config(text=self.source+'  •  Đang xử lý…')
        self.sendbtn.config(state='disabled')
        def work():
            try:self.jobs.put((callback,func(),None))
            except Exception as e:self.jobs.put((callback,None,str(e).strip() or 'Chưa xử lý được yêu cầu. Hãy kiểm tra ngày, giờ và thời lượng.'))
        threading.Thread(target=work,daemon=True).start();return True
    def process(self):
        self.after(80,self.process)
        if self.jobs.empty():return
        cb,value,error=self.jobs.get();self.busy=False;self.sendbtn.config(state='normal')
        if error is not None:
            self.status.config(text=self.source+'  •  Chưa cập nhật',fg='#f7aeae')
            if getattr(self,'last_error',None)!=error or cb.__name__=='done':self.say('Cecilia',error)
            self.last_error=error;return
        self.last_error=None;self.status.config(text=self.source+'  •  '+now().strftime('%H:%M:%S'),fg=GREEN)
        cb(value)
    def send(self):
        text=self.input.get().strip()
        if not text or self.busy or not self.store:return
        self.input.delete(0,'end');self.say('Kai',text)
        def done(reply):
            if not reply:reply='Chưa nhận được phản hồi. Hãy kiểm tra lịch trước khi gửi lại.'
            match=re.match(r'Đã thêm .*?(\d{4}-\d\d-\d\d)',reply)
            if match:
                self.day=dt.date.fromisoformat(match[1]);self.mode='Ngày'
            self.hist=(self.hist+[dict(role='user',content=text),dict(role='assistant',content=reply)])[-6:]
            self.say('Cecilia',reply);self.refresh()
        self.run(lambda:plan(dict(text=text,history=self.hist),self.store),done)
    def watch(self):
        self.after(1200,self.watch)
        if not self.busy and self.seen!=stamp():self.refresh()
    def poll(self):
        self.refresh();self.after(30000,self.poll)
    def refresh(self):
        if self.busy:return
        self.seen=stamp()
        def read():
            store=shared()
            return store,store.read()['state']
        def accept(pair):
            store,data=pair
            if type(self.store)!=type(store) or getattr(store,'code',None)!=getattr(self.store,'code',None):self.hist=[]
            self.store=store;self.source='Chung với Discord' if isinstance(store,Local) else 'Cloud + Discord'
            self.status.config(text=self.source+'  •  '+now().strftime('%H:%M:%S'))
            self.loaded(data)
        self.run(read,accept)
    def loaded(self,data):
        changed=data!=self.data;self.data=data
        if changed:self.render()
        for key,msg in due(data):
            if claim('desktop:'+('Trên máy' if isinstance(self.store,Local) else 'MyDay Cloud'),key):
                self.say('Cecilia',msg);self.bell()
                w=tk.Toplevel(self);w.title('MyDay • Nhắc việc');w.configure(bg=P);w.attributes('-topmost',True)
                label(w,msg,13,wraplength=400).pack(padx=24,pady=20);btn(w,'Đã xem',w.destroy).pack(pady=12);w.after(30000,w.destroy)
    def change(self,m):
        self.mode=m;self.render()
    def today(self):
        self.day=now().date();self.render()
    def shift(self,n):
        if self.mode=='Tháng':
            v=self.day.year*12+self.day.month-1+n;self.day=dt.date(v//12,v%12+1,1)
        else:self.day+=dt.timedelta(days=n*(7 if self.mode=='Tuần' else 1))
        self.render()
    def render(self):
        d=self.day;a=b=d
        for k,x in self.tabs.items():x.config(bg=A if k==self.mode else BOX,fg=BG if k==self.mode else FG)
        if self.mode=='Tuần':a=d-dt.timedelta(days=d.weekday());b=a+dt.timedelta(days=6)
        if self.mode=='Tháng':a=d.replace(day=1);b=d.replace(day=calendar.monthrange(d.year,d.month)[1])
        title=d.strftime('%d/%m/%Y') if a==b else a.strftime('%d/%m')+' – '+b.strftime('%d/%m/%Y')
        self.title_day.config(text=f'Tháng {d.month} / {d.year}' if self.mode=='Tháng' else title)
        rows=task_rows(self.data,a,b) if self.data else []
        self.count.config(text=f'{sum(bool(t.get("done")) for t in rows)} / {len(rows)} việc hoàn thành' if rows else 'Chưa có việc trong khoảng này. Thêm việc hoặc nhắn Cecilia.')
        self.gridmonth.pack_forget();self.tree.pack_forget();self.scroll.pack_forget()
        if self.mode=='Tháng':
            g=self.gridmonth;g.pack(fill='both',expand=True)
            for w in g.winfo_children():w.destroy()
            for i,k in enumerate(['T2','T3','T4','T5','T6','T7','CN']):
                g.columnconfigure(i,weight=1,uniform='cols');label(g,k,10,M).grid(row=0,column=i,pady=6)
            for j in range(1,7):g.rowconfigure(j,weight=1,uniform='weeks')
            for i,day in enumerate(calendar.Calendar().itermonthdates(d.year,d.month)):
                if day.month!=d.month:continue
                ts=[t for t in rows if t['date']==str(day)]
                def pick(day=day):self.day=day;self.change('Ngày')
                tile=btn(g,str(day.day)+'\n'+(str(len(ts))+' việc' if ts else ' '),pick,day==now().date())
                tile.config(padx=0,pady=0);tile.grid(row=i//7+1,column=i%7,padx=2,pady=2,sticky='nsew')
            return
        self.scroll.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True)
        previous=self.tree.yview()[0] if self.tree.get_children() else 0
        sel=self.tree.selection();self.tree.delete(*self.tree.get_children());self.rows={}
        for t in rows:
            k=str(t['id']);self.rows[k]=t
            self.tree.insert('','end',iid=k,values=(dt.date.fromisoformat(t['date']).strftime('%d/%m'),t.get('time') or '—',t['name'],'Xong' if t.get('done') else 'Cố định' if t.get('fixed') else 'Chờ'),tags=('done',) if t.get('done') else ())
        self.tree.yview_moveto(previous)
        if sel and sel[0] in self.rows:self.tree.selection_set(sel[0])
    def selected(self,finish):
        sel=self.tree.selection()
        if not sel or self.mode=='Tháng':return messagebox.showinfo('MyDay','Chọn một việc trong lịch ngày hoặc tuần.')
        t=self.rows[sel[0]]
        if t.get('done') or t.get('fixed'):return messagebox.showinfo('MyDay','Việc cố định hoặc đã xong không thể sửa ở đây.')
        if not finish:return self.edit(t)
        self.write(dict(type='complete',id=t['id']),t)
    def write(self,action,old=None):
        def change(state):
            if old and next((x for x in state['tasks'] if x['id']==old['id']),None)!=old:raise ValueError('Việc đã thay đổi, hãy làm mới lịch.')
            return apply_actions(state,[action])[0]
        def done(msg):
            if action.get('date'):self.day=dt.date.fromisoformat(action['date'])
            self.say('Cecilia',msg);self.refresh()
        return self.run(lambda:self.store.transaction(change),done)
    def dialog(self,title):
        w=tk.Toplevel(self);w.title(title);w.configure(bg=P);w.transient(self.winfo_toplevel());w.grab_set()
        label(w,title,16,A,True).pack(anchor='w',padx=24,pady=(18,8))
        return w
    def field(self,w,name,val):
        label(w,name,10,M).pack(anchor='w',padx=24,pady=(6,3))
        e=entry(w);e.config(width=38);e.insert(0,str(val));e.pack(fill='x',padx=24,ipady=5);return e
    def edit(self,t=None):
        if self.busy:return
        w=self.dialog('Sửa công việc' if t else 'Thêm công việc')
        old=t;t=t or {}
        name=self.field(w,'Tên công việc',t.get('name',''))
        date=self.field(w,'Ngày (ngày/tháng/năm)',dt.date.fromisoformat(t.get('date',str(self.day))).strftime('%d/%m/%Y'))
        time=self.field(w,'Giờ bắt đầu (24 giờ)',t.get('time') or '09:00')
        duration=self.field(w,'Thời lượng (phút)',t.get('duration') or 30)
        remind=self.field(w,'Nhắc trước (phút, 0 để chỉ nhắc đúng giờ)',t.get('reminder',10))
        def save():
            try:
                a=dict(type='move' if old else 'add',name=name.get().strip(),date=str(dt.datetime.strptime(date.get(),'%d/%m/%Y').date()),time=dt.datetime.strptime(time.get(),'%H:%M').strftime('%H:%M'),duration=int(duration.get()),reminder=int(remind.get()))
                if old:a['id']=old['id']
                from core import validate_task
                validate_task(a,self.data,a.get('id'))
            except Exception as e:return messagebox.showerror('MyDay',str(e),parent=w)
            if self.write(a,old):w.destroy()
        btn(w,'Lưu công việc',save,True).pack(fill='x',padx=24,pady=20);name.focus_set()
    def settings(self):
        if self.busy:return
        w=self.dialog('Chọn nguồn lịch')
        label(w,'App và Discord luôn dùng cùng nguồn lịch. Lịch trên máy không cần mã. Nếu chọn Cloud, Windows mã hóa và nhớ mã cho lần sau. Chọn lại lịch trên máy để quên mã. Hai nguồn không tự gộp.',10,M,wraplength=360,justify='left').pack(anchor='w',padx=24,pady=8)
        code=self.field(w,'Mã đồng bộ MyDay','');code.config(show='●')
        def choose(local):
            k=code.get().strip()
            if not local and len(k)<32:return messagebox.showerror('MyDay','Mã cần ít nhất 32 ký tự.',parent=w)
            store=Local() if local else Cloud(k)
            def switch(data):
                self.store=store;self.source='Chung với Discord' if local else 'Cloud + Discord';self.hist=[]
                self.log.config(state='normal');self.log.delete('1.0','end');self.log.config(state='disabled')
                self.greet();self.status.config(text=self.source+'  •  Đã kết nối');self.loaded(data)
            def connect():
                data=store.read()['state']
                select(store)
                return data
            if self.run(connect,switch):w.destroy()
        btn(w,'Kết nối MyDay Cloud',lambda:choose(False),True).pack(fill='x',padx=24,pady=(18,8))
        btn(w,'Dùng lịch trên máy',lambda:choose(True)).pack(fill='x',padx=24,pady=(0,20))
if __name__=='__main__':
    root=tk.Tk();root.title('MyDay • Cecilia');root.geometry('1160x740');root.minsize(960,360)
    App(root).pack(fill='both',expand=True);root.mainloop()





