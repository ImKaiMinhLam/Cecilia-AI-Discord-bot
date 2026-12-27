const assert = require('node:assert/strict')
process.env.CECILIA_PYTHON_VOICE='1'
const calls=[]
require('./classic.cjs').send=async (...args)=>{calls.push(args);return 'OK'}
const {handle}=require('./slash')
async function run(commandName,arg){
  const options={
    getString:k=>k==='che_do'?arg:null,
    getInteger:()=>arg,
    getAttachment:()=>commandName==='play'?{name:'fixture.wav',size:1024,url:'https://cdn.discordapp.com/attachments/fixture'}:null
  }
  await handle({commandName,options,user:{id:'owner'},guild:{},member:{voice:{channel:{id:'voice'}}},
    inGuild:()=>true,isChatInputCommand:()=>true,deferReply:async()=>{},editReply:async p=>assert.equal(p.content,'OK')
  },{},()=>null)
  assert.equal(calls.at(-1)[2],commandName)
  if(arg!==undefined)assert.equal(calls.at(-1)[3],arg)
}
;(async()=>{
  for(const cmd of ['join','play','queue','pause','resume','skip','clear'])await run(cmd)
  for(const mode of ['one','all','off'])await run('loop',mode)
  for(const n of [720,0])await run('timer',n)
  await run('stop')
  await run('leave')
  assert.equal(calls.length,14)
  console.log('Python voice command routing OK')
})().catch(e=>{console.error(e);process.exitCode=1})
