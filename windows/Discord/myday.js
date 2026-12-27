const {spawn}=require('child_process')
const owner=process.env.DISCORD_OWNER_ID

delete process.env.MYDAY_SYNC_CODE
const enabled=/^\d{17,20}$/.test(owner||'')
function call(job){
 return new Promise((resolve,reject)=>{
 const p=spawn((process.platform==='win32'?'.venv/Scripts/python.exe':'python3'),['-X','utf8','MyDay/bridge.py'],{windowsHide:true,timeout:260000,env:{...process.env,DISCORD_OWNER_ID:owner}})
 let out=''
 p.stdout.on('data',b=>out+=b)
 p.stderr.resume()
 p.once('error',reject);p.stdin.on('error',reject)
 p.once('close',()=>{try{resolve(JSON.parse(out))}catch{reject(Error('MyDay'))}})
 p.stdin.end(JSON.stringify(job))
 })
}
function create(rpc=call){
 let last=0,history=[],queue=Promise.resolve(),busy=false
 const relevant=/myday|lịch|nhắc|lên kế hoạch|đặt giờ|thêm cuộc|thêm task|cập nhật việc|đổi thời gian|sửa giờ|dời giờ|hoàn tất|đánh dấu|báo trước|dời|đổi giờ|đổi tên|hoàn thành|hẹn|sửa việc|thêm việc|xếp việc|rảnh|hôm nay|ngày mai|sáng mai|chiều mai|tối mai|\d{1,2}\s*(?:h|giờ|:\d{2})|thứ (?:hai|ba|tư|năm|sáu|bảy|[2-7])|chủ nhật|mấy giờ|việc gì/iu
 async function handle(m,q){
 if(process.env.CECILIA_COMMANDS_ONLY==='1'||!owner||m.guild||m.author.bot||m.webhookId||!q||m.attachments?.size||/https?:\/\//i.test(q)||m.author.id!==owner)return false
 if(Date.now()-last>600000)history=[]
 if(!relevant.test(q)&&!/[—–-]\s*\d+\s*phút/iu.test(q)&&!(history.length&&/phút|sớm|muộn|trễ|đổi|chuyển|xong|việc đó|việc này|thêm|sửa|tăng|giảm|mai|nay|^\d|đúng|đồng ý|áp dụng|lưu|lúc|tiếng|buổi|sáng|chiều|tối|kéo dài|vừa rồi/i.test(q)))return false
 if(!enabled){await m.reply('MyDay chưa kết nối. Mình chưa ghi lịch nhé.');return true}
 const job=async()=>{
 await m.channel.sendTyping().catch(()=>{})
 let result
 try{result=await rpc({op:'chat',text:q,history})}catch{result={error:'Chưa xác minh được kết quả MyDay. Hãy xem lịch trước khi thử lại.'}}
 if(result.reply){
 history=[...history,{role:'user',content:q},{role:'assistant',content:result.reply}].slice(-6)
 last=Date.now()
 }
 await m.reply(((result.error?'⚠️ ':'📅 ')+(result.error||result.reply)).slice(0,1950))
 }
 queue=queue.then(job,job)
 await queue
 return true
 }
 async function poll(client){
 if(!enabled||busy||!client.isReady())return
 busy=true
 try{
 const result=await rpc({op:'poll'})
 if(result.error){console.log('MyDay: '+result.error);return}
 for(const [key,text] of result.items){
 if(!(await rpc({op:'claim',key})).ok)continue
 try{await client.users.send(owner,{content:'⏰ '+text,allowedMentions:{parse:[]}})}
 catch{await rpc({op:'release',key});console.log('MyDay: Không gửi được DM. Kiểm tra quyền nhận tin riêng.');return}
 }
 console.log('MyDay: Lịch chung • '+(result.source||'Trên máy'))
 }catch{console.log('MyDay: Kiểm tra kết nối MyDay')}
 finally{busy=false}
 }
 function start(client){if(enabled){poll(client);setInterval(()=>poll(client),30000).unref()}}
 return {handle,poll,start}
}
module.exports={...create(),create}



module.exports.command=async (id,cmd,args)=>enabled&&id===owner?call({op:"slash",cmd,args}):{error:"Chỉ chủ lịch đã cấu hình Discord User ID mới dùng được lịch cá nhân."}
