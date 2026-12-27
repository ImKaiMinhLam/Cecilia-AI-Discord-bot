const assert=require('node:assert/strict')
const {handle,defs}=require('./slash')
const resolver=require('./resolve_music')
const calls=require('./calls')
const play=defs.find(d=>d.name==='play')
assert.deepEqual(play.options.map(o=>[o.name,o.type,o.required,o.autocomplete]),[['query',3,true,true]])
const ch={id:'1'},inputs=[],responses=[]
const realResolve=resolver.resolve
resolver.resolve=async query=>{inputs.push(query);return {error:'no match'}}
async function run(query){
 const i={user:{id:'demo'},member:{voice:{channel:ch}},guild:{},inGuild:()=>true,isChatInputCommand:()=>true,commandName:'play',
 deferReply:async()=>{},editReply:async p=>responses.push(p.content),options:{getString:k=>k==='query'?query:null}}
 await handle(i,{},()=>null)
}
;(async()=>{
 const names=['hhhhh','MISERY HARDTEKK','Bài hát!','https://example.org/track?id=1']
 for(const name of names)await run(name)
 await run('  ')
 assert.deepEqual(inputs,names)
 assert.match(responses.at(-1),/Nhập tên/)
 const chDM={author:{id:'demo'},attachments:new Map(),reply:()=>{}}
 const guild={voiceStates:{cache:new Map([['demo',{channel:ch}]])}}
 await calls.handle(chDM,'/play hhhhh',{guilds:{cache:new Map([['1',guild]])}},()=>null)
 assert.equal(inputs.length,5)
 assert.equal(inputs.at(-1),'hhhhh')
 resolver.resolve=realResolve
 const file={name:'Bình minh.mp3',id:'1',url:'https://cdn.discordapp.com/attachments/fixture',size:100}
 const jobs=[]
 let session
 const client={guilds:{cache:new Map([['1',guild]])}}
 const join=async()=>{session={uid:'demo',ch,conn:{state:{status:require('@discordjs/voice').VoiceConnectionStatus.Ready}},list:{add:j=>jobs.push(j)}}}
 await calls.handle({...chDM,attachments:new Map([['1',file]])},'phát nhạc',client,()=>session,join)
 await calls.handle(chDM,'/play binh minh',client,()=>session,join)
 assert.deepEqual(jobs.map(job=>job.url),[file.url,file.url])
 assert(!require('./uploads').find('other','binh minh'))
 console.log('Single required /play query, name, URL, empty input and DM OK')
})().catch(e=>{console.error(e);process.exitCode=1})
