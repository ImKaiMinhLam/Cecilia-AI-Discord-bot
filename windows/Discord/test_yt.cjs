const assert=require('node:assert/strict')
const {handle}=require('./slash')
const y=require('./youtube_metadata')
const requests=[]
let joins=0
const base={user:{id:'demo'},member:{voice:{channel:{id:'v'}}},guild:{},inGuild:()=>true,isChatInputCommand:()=>true,commandName:'play',
 deferReply:async()=>{},editReply:async p=>requests.push(p),options:{getString:k=>k==='query'?'Lạc Trôi Sơn Tùng':null,getAttachment:()=>null}}
;(async()=>{
 if(!process.argv.includes('--live'))y.search=async()=>[{title:'Lạc Trôi',artist:'Sơn Tùng M-TP',videoId:'abcdefghijk'}]
 await handle(base,{},()=>null,async()=>{joins++})
 assert.equal(joins,0)
 assert.equal(requests.length,1)
 assert(!requests[0].components)
 assert.match(requests[0].content,/Lạc Trôi/)
 assert.match(requests[0].content,/chưa có bản/)
 console.log(requests[0].content)
})().catch(e=>{console.error(e);process.exitCode=1})
