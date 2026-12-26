process.env.CECILIA_TEST_OFFLINE='1'
const assert=require('node:assert/strict')
const V=require('@discordjs/voice'),{handle}=require('./slash'),uploads=require('./uploads')
const ch={id:'1'},jobs=[],answers=[]
let session
const file={name:'Bình minh.mp3',id:'1',url:'https://cdn.discordapp.com/attachments/fixture',size:100}
async function play(name,attachment){
 const i={user:{id:'demo'},member:{voice:{channel:ch}},guild:{},inGuild:()=>true,isChatInputCommand:()=>true,commandName:'play',
 deferReply:async()=>{},editReply:async p=>answers.push(p),options:{getString:k=>k==='bai'?name:null,getAttachment:()=>attachment}}
 await handle(i,{},()=>session,async()=>{session={uid:'demo',ch,conn:{state:{status:V.VoiceConnectionStatus.Ready}},list:{add:j=>{jobs.push(j);return 'OK'}}}})
}
;(async()=>{
 await play('unknown')
 assert(!session)
 await play(null,file)
 await play('binh minh')
 assert.equal(jobs.length,2)
 assert.equal(jobs[1].url,file.url)
 assert(!uploads.find('other','binh minh'))
 assert(answers.every(a=>!a.components))
 assert.equal(answers.length,3)
 console.log('Auto join, queue, attachment replay, isolation and no buttons OK')
})().catch(e=>{console.error(e);process.exitCode=1})
