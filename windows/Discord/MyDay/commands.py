import datetime as dt
import re
import core

def day(value):
    today=core.now().date()
    value=(value or 'nay').strip().lower()
    if value in ('nay','hôm nay','today'):return today
    if value in ('mai','ngày mai','tomorrow'):return today+dt.timedelta(days=1)
    try:
        if '/' in value:
            d,m,*y=map(int,value.split('/'))
            if len(y)>1:raise ValueError()
            return dt.date(y[0] if y else today.year,m,d)
        return dt.date.fromisoformat(value)
    except Exception:raise RuntimeError('Ngày cần ghi hôm nay, mai hoặc DD/MM/YYYY.')

def handle(store,job):
    cmd=job['cmd'];o=job['args']
    if cmd=='calendar':
        start=day(o.get('ngay'));end=start+dt.timedelta(days=o.get('so_ngay',1)-1)
        tasks=core.task_rows(store.read()['state'],start,end)
        rows=[f'📅 {start:%d/%m/%Y}'+(f' – {end:%d/%m/%Y}' if end!=start else '')]
        for t in tasks:
            rows.append('{} {} {} {} • {} phút'.format('✅' if t.get('done') else '▫️',t['date'][5:],t.get('time') or '—',t['name'],t.get('duration',30)))
        return '\n'.join(rows) if tasks else rows[0]+'\nChưa có việc nào.'
    a={'type':{'edit':'move','done':'complete','remind':'reminder','add':'add'}[cmd]}
    if cmd=='add':a.update(name=o['ten'],duration=o.get('phut',30),reminder=o.get('nhac',10))
    if 'ngay' in o:a['date']=str(day(o['ngay']))
    if 'gio' in o:
        match=re.fullmatch(r'(\d{1,2})(?:[:h](\d{1,2})?)?',o['gio'].lower().strip())
        if not match:raise RuntimeError('Giờ cần ghi như 09:30 hoặc 9h.')
        a['time']=f'{int(match[1]):02}:{int(match[2] or 0):02}'
    if 'phut' in o:a['duration']=o['phut']
    if 'nhac' in o:a['reminder']=o['nhac']
    if 'ten_moi' in o:a['name']=o['ten_moi']
    if cmd=='edit' and len(a)==1:raise RuntimeError('Hãy chọn ít nhất một trường muốn sửa.')
    def apply(state):
        if cmd!='add':
            found=[t for t in state['tasks'] if not t.get('done') and t['name'].strip().casefold()==o['ten'].strip().casefold()]
            if o.get('ngay_cu'):found=[t for t in found if t['date']==str(day(o['ngay_cu']))]
            if len(found)!=1:raise RuntimeError('Không tìm thấy đúng một việc. Kiểm tra tên bằng /calendar và chọn ngày cũ nếu trùng tên.')
            a['id']=found[0]['id']
        return core.apply_actions(state,[a])[0]
    return store.transaction(apply)
