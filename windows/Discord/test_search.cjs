process.env.CECILIA_TEST_OFFLINE='1'
const assert=require('node:assert/strict')
const {handle,defs}=require('./slash')
const calls=require('./calls')
const data=[]
global.fetch=async url=>({ok:true,json:async()=>url.includes('deezer')?{data:[{title:'Cecilia',artist:{name:'Test'}}]}:{results:[]}})
const mock={user:{id:'test'},member:{},inGuild:()=>true,isChatInputCommand:()=>true,
 deferReply:async()=>{},editReply:async p=>data.push(p),options:{getString:k=>k==='link'?null:'Cecilia',getAttachment:()=>null}}
;(async()=>{
 for(const commandName of ['timnhac'])await handle({...mock,commandName})
 await calls.handle({author:mock.user,reply:async p=>data.push(p)},'tìm bài hát Cecilia')
 assert.equal(data.length,2)
 for(const p of data){
   assert.match(p.content,/Cecilia — Test/)
   assert.equal(p.components.flatMap(r=>r.components).length,10)
   assert.ok(p.components.every(row=>row.components.length<=5))
 }
 console.log('Slash search, play and DM passed; commands:',defs.length)
})().catch(e=>{console.error(e);process.exitCode=1})
