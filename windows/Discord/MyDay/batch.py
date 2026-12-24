import re, datetime as dt
import core
ITEM=re.compile(r'(?P<name>[^\n;]{1,225}?)\s*[—–-]\s*(?P<n>\d{1,4})\s*(?:phút|min)\b',re.I)
ASK='Bạn muốn bắt đầu danh sách'
def batch(req,cloud):
    text=req['text'].strip()
    hist=req.get('history',[])
    source=text;previous=[]
    if len(hist)>=2 and hist[-1].get('role')=='assistant' and ASK in str(hist[-1].get('content')) and not ITEM.search(text):
        if re.search('hủy|huỷ|thôi|bỏ qua',text,re.I):return 'Mình đã bỏ danh sách chờ, lịch vẫn giữ nguyên.'
        if not re.search(r'\d+\s*(?:h|:|giờ|/)|\b(?:mai|hôm nay|ngày kia)\b',text,re.I):return None
        if re.search(r'đừng|không (?:thêm|ghi|lưu|xếp)|chỉ hỏi|giả sử|gợi ý|xem lịch|\?',text,re.I):return 'Chưa lưu việc nào. '+ASK+' vào ngày nào, lúc mấy giờ?'
        source=next((m['content'] for m in reversed(hist) if m.get('role')=='user' and len(ITEM.findall(m['content']))>=2),text)
    if source!=text:
        for m in reversed(hist):
            if m.get('role')!='user':continue
            if m['content']==source:break
            previous.insert(0,m['content'])
    matches=list(ITEM.finditer(source))
    if len(matches)<2:return None
    if len(matches)>45:return 'Có hơn 45 việc. Bạn chia thành nhóm tối đa 45 việc nhé. Chưa lưu mục nào.'
    if re.search(r'đừng|không (?:thêm|ghi|lưu|xếp)|chỉ hỏi|ví dụ|giả sử|hủy|xoá|xóa',source,re.I):return 'Mình giữ nguyên lịch nhé.'
    head=source[:matches[0].start()]
    head+=' '+source[matches[-1].end():]
    if re.search(r'gợi ý|đề xuất|đừng|không lưu|chỉ xem|không thêm|tính tổng',source,re.I):
        return f'Tổng thời lượng {len(matches)} việc là {sum(int(m["n"]) for m in matches)} phút. Chưa ghi vào lịch.'
    items=[]
    for m in matches:
        name=re.sub(r'^\s*(?:[-•*]|\d+[.)])\s*','',m['name']).strip()
        if not items and re.search(r'\d+\s*(?:h|giờ|:\d\d)|lịch|ngày mai|hôm nay',name,re.I):
            parts=re.split(r':(?!\d)|,\s+|\s+(?=1[.)]\s)',name)
            if len(parts)>1:head+=' '+' '.join(parts[:-1]);name=parts[-1].strip()
        items.append((name,int(m['n'])))
    total=sum(n for _,n in items)
    now=core.now()
    if len(re.findall(r'\d+\s*(?:phút|min)\b',source,re.I))>len(items) or any(not a or len(a)>220 for a,n in items):return 'Có dòng chưa rõ. Mỗi dòng cần ghi tên việc — số phút. Chưa lưu việc nào.'
    day=None;starttime=None;limit=None
    summary=f'{len(items)} việc cần {total//60} giờ'+(f' {total%60} phút' if total%60 else '')
    for part in [head,*previous]+([text] if source!=text else []):
        dates=re.findall(r'\b\d{1,2}/\d{1,2}(?:/\d{4})?\b|\b(?:mai|hôm nay|ngày kia)\b',part.lower())
        times=list(re.finditer(r'\b(\d{1,2})\s*(?:h|giờ|:)(\d{1,2})?(?!\d)',part,re.I))
        if len(dates)>1 or len(times)>2 or (len(times)==2 and not re.search(r'đến|tới|[-–—]',part[times[0].end():times[1].start()],re.I)):
            return 'Chưa lưu việc nào. '+ASK+' vào ngày nào và trong khung giờ nào?'
        try:
            if dates:
                if '/' in dates[0]:
                    d,m,*y=map(int,dates[0].split('/'));day=dt.date(y[0] if y else now.year,m,d)
                else:day=now.date()+dt.timedelta(days={'mai':1,'hôm nay':0,'ngày kia':2}[dates[0]])
            if times:
                def clock(t):
                    h=int(t[1]);minute=int(t[2] or 0)
                    if h<12 and re.match(r'\s*(chiều|tối)',part[t.end():],re.I):h+=12
                    return dt.time(h,minute)
                starttime=clock(times[0]);limit=clock(times[1]) if len(times)==2 else None
        except ValueError:return 'Ngày hoặc giờ chưa hợp lệ. '+ASK+' vào ngày nào, lúc mấy giờ?'
    if not starttime:
        return summary+'. '+ASK+(' lúc mấy giờ ngày '+day.strftime('%d/%m')+'?' if day else ' vào ngày nào, lúc mấy giờ?')+' Chưa lưu việc nào.'
    window=f'{starttime:%H:%M}'+(f'–{limit:%H:%M}' if limit else '')
    finish=dt.datetime.combine(now.date(),starttime)+dt.timedelta(minutes=total)
    if limit and finish>dt.datetime.combine(now.date(),limit):
        return f'{summary}, không đủ chỗ trong khung {window}. Chưa lưu việc nào. {ASK} trong khung giờ nào khác?'
    if day is None:
        return f'{summary}. Mình đã nhớ khung {window}. {ASK} vào ngày nào? Chỉ cần trả lời “mai” hoặc ghi ngày/tháng. Chưa lưu việc nào.'
    start=dt.datetime.combine(day,starttime,core.TZ)
    if start<now.replace(second=0,microsecond=0):return 'Giờ bắt đầu đã qua. Chưa lưu việc nào. '+ASK+' vào ngày nào khác?'
    actions=[];cursor=start
    for name,n in items:
        if cursor.date()!=day or cursor+dt.timedelta(minutes=n)>start.replace(hour=23,minute=59):
            return 'Danh sách kéo dài sang ngày khác. Chưa lưu việc nào. '+ASK+' vào ngày nào, lúc mấy giờ?'
        actions.append(dict(type='add',name=name,date=str(day),time=cursor.strftime('%H:%M'),duration=n,reminder=10))
        cursor+=dt.timedelta(minutes=n)
    def write(state):
        try:return core.apply_actions(state,actions)
        except ValueError as e:raise ValueError(f'{e} Chưa lưu việc nào. '+ASK+' vào ngày nào, lúc mấy giờ?')
    try:cloud.transaction(write)
    except ValueError as e:return str(e)
    return f'Đã thêm {len(items)} việc ngày {day}, từ {start:%H:%M} đến {cursor:%H:%M}.\n'+'\n'.join(f'{a["time"]}  {a["name"]} ({a["duration"]} phút)' for a in actions)


