const {spawn}=require('node:child_process')
const fs=require('node:fs')
const pending=new Map()
let child,seq=0,ready=false
const status=text=>{
  console.log('Python: '+text)
  try{fs.appendFileSync('classic-status.txt',new Date().toISOString()+' '+text+'\n')}catch{}
}
function start(token,client,failures=0){
  status('Đang kết nối Discord…')
  child=spawn('.venv/Scripts/python.exe',['-X','utf8','-u','classic_voice.py'],{
    windowsHide:true,env:{...process.env,CECILIA_BOT_TOKEN:token},stdio:['pipe','pipe','ignore']
  })
  let ended=false
  const closed=()=>{
    if(ended)return
    ended=true
    ready=false
    for(const done of pending.values())done('Voice Python đã dừng.')
    const delay=Math.min(300,10*2**Math.min(failures,5))
    status('Voice Python đã dừng. Thử lại sau '+delay+' giây.')
    setTimeout(()=>start(token,client,failures+1),delay*1000).unref()
  }
  child.once('error',closed)
  child.once('exit',closed)
  child.stdin.on('error',()=>{})
  require('node:readline').createInterface({input:child.stdout}).on('line',line=>{
    let msg
    try{msg=JSON.parse(line)}catch{return}
    if(ended)return
    if(msg.ready){
      failures=0
      ready=true
      status('Voice Python đã kết nối Discord.')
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
module.exports={start,send}
