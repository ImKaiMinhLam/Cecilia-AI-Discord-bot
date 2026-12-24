import json,os,re
from pathlib import Path
HOME=Path(os.environ.get('APPDATA',Path.home()))/'CeciliaMyDay'
FILE=HOME/'preferences.json'
DEFAULT={'chat':['mình','bạn'],'dm':['mình','bạn'],'guild':['mình','bạn'],'voice':['em','anh'],'myday':['mình','bạn']}
def prefs():
    try:return json.loads(FILE.read_text('utf-8-sig'))
    except (OSError,ValueError):return {}
def pair(channel):
    return prefs().get('pairs',{}).get(channel,DEFAULT[channel])
def instruction(channel):
    me,you=pair(channel)
    return f' Người đang nói chuyện với bạn chính là Kai. Kai và “{you}” là cùng một người. Trong tiếng Việt bạn là Cecilia, luôn xưng “{me}” và gọi Kai là “{you}”, kể cả khi Kai dùng tên riêng. Nếu được hỏi cách xưng hô, trả lời “{me.capitalize()} xưng {me} và gọi Kai là {you} ạ.” Không đổi nội dung trích dẫn.'
def save(pairs,voice,speed):
    for values in pairs.values():
        for v in values:
            if not re.fullmatch(r"[\w .’'-]{1,30}",v):raise ValueError('Xưng hô cần từ 1 đến 30 ký tự, không để trống.')
    HOME.mkdir(exist_ok=True,parents=True)
    tmp=FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(pairs=pairs,voice=voice,speed=speed),ensure_ascii=False),encoding='utf8')
    tmp.replace(FILE)
