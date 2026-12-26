const assert=require('node:assert/strict')
const {handle}=require('./slash')
const {Playlist}=require('./playlist')
const ch={id:'test'},uid='mock-owner'
process.env.DISCORD_OWNER_ID=uid
const list=new Playlist(()=>{},()=>{})
const session={list,uid,ch,music:true}
async function run(commandName,name){
 let answer
 const i={user:{id:uid},member:{voice:{channel:ch}},guild:{},inGuild:()=>true,isChatInputCommand:()=>true,commandName,
 deferReply:async()=>{},editReply:async p=>{answer=p.content;assert(!p.components)},options:{getString:k=>k==='bai'?name:null,getAttachment:()=>null}}
 await handle(i,{},()=>session)
 console.log(commandName,name||'',answer)
 return answer
}
;(async()=>{
 list.add({file:'A'});list.add({file:'B'});list.mode='all';list.timer(15)
 const deadline=list.deadline
 if(process.argv.includes('--live')){
   const result=await run('play','MISERY HARDTEKK')
   assert.match(result,/MISERY.*HARDTEKK/i)
   assert.match(result,/chưa có bản/)
   assert.equal(list.current.file,'A');assert.equal(list.queue.length,1)
 }
 await run('clearqueue')
 assert.equal(list.queue.length,0);assert.equal(list.mode,'all');assert.equal(list.deadline,deadline)
 await run('stopmusic')
 assert.equal(list.current,null);assert.equal(list.mode,'off');assert.equal(list.deadline,0)
 delete process.env.SOUNDCLOUD_ACCESS_TOKEN
 const resolver=require('./resolve_music')
 assert.match((await resolver.resolve('sc: example',uid)).error,/SoundCloud/)
 process.env.SOUNDCLOUD_ACCESS_TOKEN='test'
 global.fetch=async()=>({ok:true,json:async()=>({collection:[{title:'New Math',user:{username:'Tom Lehrer'}}]})})
 assert.match((await resolver.resolve('sc: example',uid)).job.label,/New Math/)
 console.log('Legacy aliases and mocked SoundCloud lookup OK')
})().catch(e=>{console.error(e);process.exitCode=1})
