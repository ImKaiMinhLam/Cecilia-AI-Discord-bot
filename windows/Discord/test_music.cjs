const assert=require('node:assert/strict')
const {Playlist}=require('./playlist')
const calls=require('./calls')
const slash=require('./slash')
const fs=require('node:fs'),os=require('node:os'),path=require('node:path')
const songs=require('./songs')
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'cecilia-library-'))
const names=['Đêm hè.mp3','Đêm hè acoustic.wav','Lá rơi.flac']
try{
 for(const f of names)fs.writeFileSync(path.join(dir,f),'')
 assert.equal(songs.find('dem he',dir)[0].file,names[0])
 assert.equal(songs.find('roi la',dir)[0].file,names[2])
 assert.equal(songs.find('đêm',dir).length,2)
}finally{
 for(const f of names)fs.rmSync(path.join(dir,f),{force:true})
 fs.rmdirSync(dir)
}
const played=[]
let done
const list=new Playlist((job,cb)=>{played.push(job.file);done=cb},()=>{})
const ch={id:'2'},s={list,uid:'1',ch}
async function command(name,value){
 let ret
 const i={isChatInputCommand:()=>true,commandName:name,user:{id:'1'},guild:{},member:{voice:{channel:ch}},inGuild:()=>true,
 options:{getInteger:()=>value,getString:()=>value},deferReply:async()=>{},editReply:async p=>{ret=p.content}}
 await slash.handle(i,{},()=>s)
 assert.ok(ret&&!ret.startsWith('Chưa thực'),name)
 return ret
}
;(async()=>{
 list.add({file:'A'});list.add({file:'B'})
 assert.match(await command('queue'),/1\. B/)
 await command('loop','one');done(true)
 assert.deepEqual(played,['A','A'])
 await command('loop','all');done(true)
 assert.equal(list.current.file,'B');assert.equal(list.queue[0].file,'A')
 const stale=done
 await command('skip');stale(true)
 assert.equal(list.current.file,'A')
 await command('timer',20);assert.ok(list.deadline>Date.now())
 await command('timer',0);assert.equal(list.deadline,0)
 await command('clear');assert.equal(list.queue.length,0)
 list.add({file:'C'});done(false);assert.equal(list.current.file,'C')
 list.timer(.0002)
 await new Promise(r=>setTimeout(r,50))
 assert.equal(list.current,null);assert.equal(list.mode,'off')
 console.log('OK: search, slash controls, queue, skip, both loops, stale callback, clear, error, timer cancel and expiry')
})().catch(e=>{console.error(e);process.exitCode=1})
