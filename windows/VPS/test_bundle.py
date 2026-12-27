import json,os,subprocess,sys,tarfile,tempfile
from pathlib import Path
base=Path(os.environ.get('CECILIA_TEST_APP','Discord')).resolve()
with tempfile.TemporaryDirectory() as tmp:
    with tarfile.open(sys.argv[1]) as bundle:
        assert all(x.isfile() and not x.name.endswith(('.dpapi','.sqlite','.env','.log')) for x in bundle)
        bundle.extractall(tmp,filter='data')
    app=Path(tmp)/'cecilia/Discord'
    env=dict(os.environ,APPDATA=tmp,CECILIA_COMMANDS_ONLY='1',DISCORD_OWNER_ID='123456789123456789',NODE_PATH=str(base/'node_modules'))
    def run(args,stdin=''):
        return subprocess.run(args,cwd=app,env=env,input=stdin,stdout=subprocess.PIPE,text=True,encoding='utf8',check=True).stdout
    def bridge(**job):
        return json.loads(run([sys.executable,'-X','utf8','MyDay/bridge.py'],json.dumps(job)))
    print(run(['node','--max-old-space-size=96','bot.js','--test'])[-85:])
    assert 'error' in bridge(op='chat',text='test',history=[])
    args=dict(ten='CeciliaTest',ngay='mai',gio='09:00',phut=30,nhac=5)
    print(bridge(op='slash',cmd='add',args=args))
    assert 'CeciliaTest' in bridge(op='slash',cmd='calendar',args=dict(ngay='mai'))['reply']
    run([sys.executable,'-c',"""import sys,datetime as dt
sys.path.insert(0,'MyDay')
import core,storage
when=core.now()+dt.timedelta(days=1)
when=when.replace(hour=8,minute=55,second=0,microsecond=0)
items=core.due(storage.Local().read()['state'],when)
assert any('CeciliaTest' in text for key,text in items)
"""])
    assert bridge(op='claim',key='fixture')['ok']
    assert not bridge(op='claim',key='fixture')['ok']
    print('Calendar, deduplication and chat rejection OK')
    print(run(['node','-e',"""const assert=require('node:assert/strict')
const s=require('./slash')
global.fetch=()=>{throw Error('Unexpected network request')}
;(async()=>{for(const cmd of ['ask','chat']){
let reply;await s.handle({commandName:cmd,options:{},isChatInputCommand:()=>true,inGuild:()=>true,deferReply:async()=>{},editReply:async p=>reply=p.content})
assert.match(reply,/AI đang tắt/)
}console.log('AI disabled OK')})()"""]))
