const assert = require('node:assert/strict')
const {defs,handle}=require('./slash')
assert.equal(defs.filter(d=>d.name==='chat').length,1)
const seen=[]
global.fetch=async (url,opts)=>{
  seen.push(JSON.parse(opts.body).messages)
  return {ok:true,json:async()=>({message:{content:'OK'}})}
}
async function run(user,priv,channel='one'){
  let deferred,reply
  const i={commandName:'chat',isChatInputCommand:()=>true,inGuild:()=>true,
    options:{getString:()=> 'xin chào',getBoolean:()=>priv},
    user:{id:user},channelId:channel,deferReply:async opts=>{deferred=opts},editReply:async p=>{reply=p}}
  await handle(i)
  assert.equal(!!deferred.flags,priv)
  assert.deepEqual(reply.allowedMentions.parse,[])
  assert.equal(reply.content,'OK')
}
;(async()=>{
  await run('1',true)
  await run('1',true)
  await run('2',true)
  await run('1',false)
  await run('1',true,'two')
  assert.deepEqual(seen.map(m=>m.length),[2,4,2,2,2])
  console.log('Chat context and privacy OK')
})().catch(e=>{console.error(e);process.exitCode=1})
