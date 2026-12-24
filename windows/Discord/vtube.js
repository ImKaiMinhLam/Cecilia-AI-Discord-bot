const WebSocket=require('ws')
const fs=require('node:fs'),path=require('node:path')
const home=path.join(process.env.APPDATA,'CeciliaMyDay')
fs.mkdirSync(home,{recursive:true})
const tokenFile=path.join(home,'vts-auth.txt')
const plugin={pluginName:'Cecilia',pluginDeveloper:'Cecilia'}
let socket,id=0,ready=false,connecting=false,model='',expressions=[],timer,expires=0,mood='idle',lip=null,active=null
const pending=new Map()
function status(t){console.log('VTube: '+t);fs.writeFileSync(path.join(home,'avatar-status.txt'),t)}
function request(messageType,data={},timeout=15000){
 return new Promise((resolve,reject)=>{
 if(socket?.readyState!==1)return reject(Error('Chưa kết nối'))
 const requestID='C'+(++id)
 const timeoutId=setTimeout(()=>{pending.delete(requestID);reject(Error('Quá thời gian'))},timeout)
 pending.set(requestID,msg=>{
 clearTimeout(timeoutId)
 if(msg.messageType==='APIError')reject(Error('API '+msg.data.errorID))
 else resolve(msg.data)
 })
 socket.send(JSON.stringify({apiName:'VTubeStudioPublicAPI',apiVersion:'1.0',requestID,messageType,data}))
 })
}
async function connect(){
 if(connecting||ready)return
 connecting=true
 try{
 socket=new WebSocket('ws://127.0.0.1:8001')
 socket.onmessage=e=>{let m;try{m=JSON.parse(e.data)}catch{return}if(!m)return;const cb=pending.get(m.requestID);pending.delete(m.requestID);cb?.(m)}
 socket.onclose=()=>{ready=false;active=null;lip=null;clearInterval(timer)}
 await new Promise((ok,no)=>{socket.onopen=ok;socket.onerror=()=>no(Error('Hãy mở VTube Studio và bật Start API'))})
 let token=fs.existsSync(tokenFile)?fs.readFileSync(tokenFile,'utf8'):''
 const auth=async()=> (await request('AuthenticationRequest',{...plugin,authenticationToken:token})).authenticated
 if(!token||!(await auth())){
 status('Chọn Allow cho Cecilia trong VTube Studio')
 token=(await request('AuthenticationTokenRequest',plugin,120000)).authenticationToken
 if(token)fs.writeFileSync(tokenFile,token,{mode:0o600});if(!token||!(await auth()))throw Error('Chưa được cấp quyền')
 fs.writeFileSync(tokenFile,token,{mode:0o600})
 }
 ready=true
 await refresh()
 timer=setInterval(tick,50)
 return true
 }catch(e){status(e.message);ready=false;socket?.close();return false}
 finally{connecting=false}
}
async function refresh(){
 const data=await request('CurrentModelRequest')
 model=data.modelLoaded?data.modelName:''
 expressions=model?(await request('ExpressionStateRequest',{details:false})).expressions:[]
 status(model||'Hãy chọn model trong VTube Studio')
}
const aliases={shy:'shy',sad:'namida',nervous:'sweat',shock:'pale01',think:'think',write:'writenote',bashful:'shy2',surprise:'sur1'}
const poses={idle:[.28,0,0,1],happy:[.94,3,3,.82],shy:[.58,8,-5,.7],sad:[.04,-4,-7,.65],surprise:[.48,0,6,1],think:[.22,-9,3,.85],sway:[.86,0,1,.94],shake:[.22,0,0,1],nervous:[.28,4,-2,.86],shock:[.02,-2,5,1],write:[.26,2,-8,.78],bashful:[.55,-6,-6,.64],angry:[.02,2,-3,.56],wink:[.96,-8,3,1],sleepy:[.3,9,-6,.22],laugh:[1,0,3,.22],nod:[.7,2,0,1]}
let nextIdle=Date.now()+7000,auto=true,smooth=[.28,0,0,1],nextBlink=0
let frames=0,lastBlink=0,lastModel=0,animating=false,changing=false,desired='',testError=''
function emotion(t){
 if(/xin chào|^chào|hello|^hi\b|tạm biệt|👋/iu.test(t))return 'sway'
 if(/lắc đầu|^(không|chưa|sai rồi|no\b)|không đồng ý/iu.test(t))return 'shake'
 if(/gật đầu|^(vâng|ừ|đúng|dạ|ok|được|yes\b)|đồng ý/iu.test(t))return 'nod'
 if(/haha|hihi|😂|🤣/iu.test(t))return 'laugh'
 if(/chúc ngủ|buồn ngủ|ngủ ngon|😴/iu.test(t))return 'sleepy'
 if(/ghi chú|ghi chép|ghi lại|lên lịch|đã thêm/iu.test(t))return 'write'
 if(/hồi hộp|lo lắng|😅/iu.test(t))return 'nervous'
 if(/nháy mắt|😉/iu.test(t))return 'wink'
 if(/sợ quá|hết hồn|😱/iu.test(t))return 'shock'
 if(/ngại|xấu hổ|thẹn|🥰|😳/iu.test(t))return 'shy'
 if(/giận|tức quá|😡/iu.test(t))return 'angry'
 if(/buồn|khóc|nhớ quá|😢|😭/iu.test(t))return 'sad'
 if(/bất ngờ|wow|trời ơi|😮|😲/iu.test(t))return 'surprise'
 if(/suy nghĩ|để mình nghĩ|🤔/iu.test(t))return 'think'
 return 'happy'
}
async function expression(){
 if(changing)return
 changing=true
 try{
 if(active&&active!==desired+'.exp3.json'){await request('ExpressionActivationRequest',{expressionFile:active,active:false});active=null}
 if(!active&&desired){
 const e=expressions.find(x=>x.file?.split('/').pop().toLowerCase()===desired.toLowerCase()+'.exp3.json')
 if(e&&!e.active){
 const current=await request('ExpressionStateRequest',{details:false})
 if(current.expressions.some(x=>x.file===e.file&&x.active))return
 await request('ExpressionActivationRequest',{expressionFile:e.file,active:true});active=e.file;frames++
 }
 }
 }catch(e){testError=e.message}finally{changing=false}
}
function react(kind,levels=[]){
 if(kind==='wave')kind='sway'
 if(!levels.length&&lip?.levels.length&&Date.now()-lip.start<lip.levels.length*50)levels=lip.levels.slice(Math.floor((Date.now()-lip.start)/50))
 mood=Object.hasOwn(poses,kind)?kind:'idle';nextIdle=Date.now()+10000;expires=Date.now()+Math.max(3000,levels.length*50)
 lip={levels,start:Date.now()}
 desired=aliases[mood]||''
 if(ready)expression()
}
async function tick(){
 if(!ready||animating)return
 animating=true
 try{
 const now=Date.now()
 if(now-lastModel>12000){lastModel=now;await refresh()}
 if(!model)return
 if(expires&&now>expires){expires=0;desired='';mood='idle';lip=null;await expression()}
 const t=now/1000
 if(now>nextBlink){lastBlink=now;nextBlink=now+2600+Math.random()*3400}
 if(auto&&!expires&&now>nextIdle){
    react(['nod','happy','think','wink','shake'][Math.floor(Math.random()*5)])
    nextIdle=now+18000+Math.random()*25000
 }
 const elapsed=(now-(lip?.start||now))/1000
 smooth=smooth.map((v,i)=>v+(poses[mood][i]-v)*.24)
 const [smile,tilt,pitch,open]=smooth
 const eye=Math.min(1,Math.abs(now-lastBlink-100)/90)*open
 const mouth=lip?.levels[Math.floor(elapsed*20)]||0
 const pulse=(span,cycles)=>elapsed<span?Math.sin(Math.PI*elapsed/span)**.7*Math.sin(2*Math.PI*cycles*elapsed/span):0
 const sway=mood==='sway'?pulse(2.7,2):0
 const shake=mood==='shake'?pulse(1.65,2.25):0
 const nod=mood==='nod'?pulse(1.6,2):0
 const breath=Math.sin(t*1.3)
 const values={
 FaceAngleX:2.5*Math.sin(t*.83)+16*shake+10*sway,
 FaceAngleY:1.6*breath+pitch+11*nod+(mood==='laugh'?3*Math.sin(elapsed*13):mouth*2),
 FaceAngleZ:2*Math.sin(t*.63)+tilt+16*sway+2*shake,
 EyeOpenLeft:mood==='wink'&&elapsed<.68?0:eye,EyeOpenRight:eye,MouthSmile:smile,MouthOpen:mouth}
 await request('InjectParameterDataRequest',{faceFound:true,mode:'set',parameterValues:Object.entries(values).map(([id,value])=>({id,value}))},2500)
 frames++
 }catch(e){if(testError!==e.message)status(e.message);testError=e.message}
 finally{animating=false}
}
const eventfile=path.join(home,'avatar-event.json')
function signal(text,pcm){
 const levels=[]
 if(pcm)for(let i=0;i<pcm.length;i+=9600){
 let sum=0,n=0
 for(let j=i;j+1<Math.min(i+9600,pcm.length);j+=16){sum+=pcm.readInt16LE(j)**2;n++}
 levels.push(Math.min(1,Math.sqrt(sum/(n||1))/5400))
 }
 try{fs.writeFileSync(eventfile,JSON.stringify({time:Date.now(),kind:emotion(text),levels}))}catch{}
}
async function shutdown(){
 clearInterval(timer);desired='';await expression()
 socket?.close();process.exit()
}
async function main(){
 if(process.argv.includes('--demo')){
 if(!await connect())return process.exit(1)
 lastModel=Date.now()
 console.log(expressions.map(x=>x.file).join(','))
 react('shy',Array.from({length:38},(_,i)=>Math.abs(Math.sin(i*.4))*.5))
 setTimeout(async()=>{console.log('Frames',frames,'Active',active,'Error',testError);await shutdown()},2200)
 return
 }
 const lock=path.join(home,'avatar.pid')
 if(fs.existsSync(lock)){
 const pid=Number(fs.readFileSync(lock,'utf8'))
 try{if(pid>0){process.kill(pid,0);return}}catch{}
 }
 fs.writeFileSync(lock,String(process.pid))
 process.on('exit',()=>{try{if(fs.readFileSync(lock,'utf8')===String(process.pid))fs.unlinkSync(lock)}catch{}})
 let seen=0
 const stopfile=path.join(home,'avatar.stop')
 if(fs.existsSync(stopfile))fs.unlinkSync(stopfile)
 const started=Date.now()
 setInterval(()=>{
 if(fs.existsSync(stopfile))return shutdown()
 auto=!fs.existsSync(path.join(home,'avatar-manual'))
 try{
 const ev=JSON.parse(fs.readFileSync(eventfile,'utf8'))
 if(ev.time>seen&&ev.time>=started&&Date.now()-ev.time<3000){seen=ev.time;react(auto||ev.manual?ev.kind:"idle",ev.levels)}
 }catch{}
 },50)
 await connect()
 setInterval(()=>{if(!ready&&!connecting&&fs.existsSync(tokenFile))connect()},6000)
}
if(require.main===module)main()
function publicSpeech(text){
 try{
 if(Date.now()-fs.statSync(path.join(home,'voice-auto')).mtimeMs<5000)
 fs.writeFileSync(path.join(home,'public-speech.json'),JSON.stringify({time:Date.now()/1000,text:text.slice(0,650)}))
 }catch{}
}
module.exports={signal,emotion,publicSpeech}







