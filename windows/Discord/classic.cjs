const {spawn}=require('node:child_process')
const fs=require('node:fs')
const pending=new Map()
let child,seq=0,ready=false
const status=text=>{
  console.log('Python: '+text)
  if(process.env.CECILIA_CHECK_VOICE==='1')fs.appendFileSync('classic-status.txt',new Date().toISOString()+' '+text+'\n')
}
function start(token,client){
  if(process.env.CECILIA_CHECK_VOICE==='1')fs.writeFileSync('classic-status.txt','')
  child=spawn('.venv/Scripts/python.exe',['-X','utf8','-u','classic_voice.py'],{
    windowsHide:true,env:{...process.env,CECILIA_BOT_TOKEN:token},stdio:['pipe','pipe','ignore']
  })
  const closed=()=>{
    ready=false
    for(const done of pending.values())done('Voice Python đã dừng.')
    status('Voice Python đã dừng. Kết nối lại bot để thử lại.')
  }
  child.once('error',closed)
  child.once('exit',closed)
  child.stdin.on('error',()=>{})
  require('node:readline').createInterface({input:child.stdout}).on('line',line=>{
    let msg
    try{msg=JSON.parse(line)}catch{return}
    if(msg.ready){
      ready=true
      status('Voice Python đã kết nối Discord.')
      if(process.env.CECILIA_CHECK_VOICE==='1'){
        const check=()=>probe(client).catch(e=>status('Kiểm tra lỗi '+e.name))
        if(client.isReady())check()
        else client.once('clientReady',check)
      }
    }else pending.get(msg.id)?.(msg.result)
  })
}
function send(uid,channel,cmd,arg){
  if(!ready)return Promise.resolve('Voice Python chưa kết nối.')
  return new Promise(resolve=>{
    const id=++seq
    const timer=setTimeout(()=>pending.get(id)?.('Voice Python quá thời gian phản hồi.'),35000)
    pending.set(id,text=>{clearTimeout(timer);pending.delete(id);resolve(text)})
    child.stdin.write(JSON.stringify({id,uid,channel,cmd,arg})+'\n')
  })
}
async function probe(client){
  const uid=process.env.DISCORD_OWNER_ID
  const channels=[...client.guilds.cache.values()].map(g=>g.voiceStates.cache.get(uid)?.channel).filter(Boolean)
  if(channels.length!==1)return status('Không xác định được một kênh voice của chủ bot.')
  const ch=channels[0]
  if(ch.guild.members.me.voice.channelId)return status('Đã có phiên voice. Bỏ qua kiểm tra.')
  const result=await send(uid,ch.id,'join')
  status(result)
  if(!result.startsWith('Đã kết nối'))return
  try{
    const m={author:{id:uid},guild:ch.guild,member:{voice:{channel:ch}},attachments:new Map(),reply:status}
    await require('./calls').handle(m,'play MISERY HARDTEKK',client,()=>null)
  }finally{await send(uid,ch.id,'probe_end')}
}
module.exports={start,send}
