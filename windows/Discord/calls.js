const V=require('@discordjs/voice')
const {spawn}=require('node:child_process')
const online=require('./open_music')
const songs=require('./songs'),catalog=require('./catalog')
const ext=/\.(mp3|wav|flac|ogg|opus|m4a)$/i
const cooldown=new Map()
function channel(m,client){
 if(m.guild)return m.member?.voice?.channel
 const found=[...client.guilds.cache.values()].map(g=>g.voiceStates.cache.get(m.author.id)?.channel).filter(Boolean)
 return found.length===1?found[0]:null
}
const {Playlist,labels}=require('./playlist')
function endMusic(s){s?.list?.stop()}
function halt(s){
 const p=s.music
 if(!p)return
 s.music=null
 if(p.idle)s.player.off(V.AudioPlayerStatus.Idle,p.idle)
 p.kill();s.player.stop(true)
}
function startMusic(s,job,m){
 if(!s.list)s.list=new Playlist((track,finish)=>stream(s,track,finish),()=>halt(s))
 const first=!s.list.current
 const status=s.list.add(job)
 if(first&&s.music)s.music.notify=t=>m.reply(t).catch(()=>{})
 return m.reply(status)
}
function stream(s,job,finish){
 const p=spawn('.venv/Scripts/python.exe',['-X','utf8','music.py'],{windowsHide:true,timeout:1300000})
 s.music=p
 let started=false
 const failed=()=>{
   if(s.music!==p)return
   p.notify?.(job.openId!=null?'Không mở được luồng nhạc trực tuyến. Thử lại hoặc chọn bản khác nhé.':'Không đọc được bài này. Kiểm tra định dạng và giới hạn 32 MB.')
   finish(false)
 }
 p.on('error',failed);p.stdin.on('error',failed);p.stderr.resume()
 p.on('close',code=>{if(code!==0||!started)failed()})
 p.stdout.once('readable',()=>{
   if(s.music!==p||!p.stdout.readableLength)return failed()
   try{
     const track=V.createAudioResource(p.stdout,{inputType:V.StreamType.Raw,inlineVolume:true})
     track.volume.setVolume(0.45)
     started=true
     p.idle=()=>finish(p.exitCode===null||p.exitCode===0)
     s.player.once(V.AudioPlayerStatus.Idle,p.idle)
     s.player.play(track)
   }catch{failed()}
 })
 p.stdin.end(JSON.stringify(job))
}
function button(m,url,label,content){
 return m.reply({content,components:[{type:1,components:[{type:2,style:5,label,url}]}]})
}
async function handle(m,q,client,get,join,stop){
 const t=q.trim().replace(/[.!?]+$/,'')
 const answer=async text=>{await m.reply(text);return true}
 const search=t.match(/^(?:cecilia[, ]+)?(?:tìm|tim|kiếm)(?: giúp (?:mình|anh|ma ma))? (?:bài hát|bài|nhạc)\s+(.+)$/iu)
 if(search){await m.reply(await catalog.discover(search[1]));return true}
 const invite=/^(?:mời|invite|rủ|gửi (?:link|lời mời)|cho (?:mình|tớ) link mời)/iu.test(t)
 const target=t.match(/<@!?(\d+)>/)
 if(invite&&!target&&(/bot|cecilia|server|máy chủ/i.test(t)||/^invite$/i.test(t))){
   const url=client.generateInvite({scopes:['bot'],permissions:['ViewChannel','SendMessages','ReadMessageHistory','Connect','Speak','AddReactions']})
   await button(m,url,'Mời Cecilia','Chọn server bạn quản lý để thêm mình nhé 💜')
   return true
 }
 const play=t.match(/^(?:(?:bạn|cecilia)\s+)?(?:phát|mở|bật|chơi|play)(?:\s+(?:nhạc|bài|bản nhạc))?\s*(.*)$/iu)
 const file=[...m.attachments.values()].find(a=>ext.test(a.name))
 const link=q.match(/https?:\/\/[^\s<>]+/i)?.[0]
 const music=play&&(/^(?:(?:bạn|cecilia) )?(?:(?:mở|bật|phát|chơi) (?:nhạc|bài|bản nhạc)|play\b)/iu.test(t)||file||link)
 const enter=/^(?:voice|join|join call|(?:vào|tham gia|join|kết nối)(?: kênh)? (?:voice|call|thoại|cuộc gọi))(?:\s+(?:đi|nha|nhé|với|mình|tớ|giúp|tui|được không))*$/iu.test(t)
 const leave=/^(?:leave|rời (?:kênh|call|voice|cuộc gọi)|thoát (?:call|voice)|ngắt kết nối)(?: đi| nhé| nha)?$/iu.test(t)
 const control=t.match(/^(dừng nhạc|tắt nhạc|stop|tạm dừng|pause|phát tiếp|tiếp tục nhạc|resume)(?: nhạc)?(?: đi| nhé| nha)?$/iu)
const extra=t.match(/^(queue|hàng đợi|danh sách nhạc|skip|bỏ qua|qua bài|bài tiếp|clear|xóa hàng đợi|loop|lặp|timer|hẹn giờ tắt nhạc|tắt nhạc sau|hủy hẹn giờ nhạc)(?:\s+(.+))?$/iu)
 if(!extra&&!music&&!enter&&!leave&&!control&&!(invite&&target))return false
 const ch=channel(m,client)
 if(!ch)return answer('Bạn vào một kênh thoại có Cecilia trước nhé.')
 if(invite&&target){
   if(!m.guild)return answer('Bạn gắn thẻ người muốn mời trong server nhé.')
   const member=m.mentions.members?.get(target[1])
   if(!member||member.user.bot||member.id===m.author.id||!ch.permissionsFor(member)?.has(['ViewChannel','Connect']))return answer('Hãy chọn một bạn trong server có quyền vào kênh này nhé.')
   if(member.voice.channelId===ch.id)return answer('Bạn ấy đang ở trong kênh rồi 😊')
   const key=member.id
   if(Date.now()-(cooldown.get(key)||0)<300000)return answer('Mình vừa mời bạn ấy rồi. Chờ 5 phút trước khi mời lại nhé.')
   cooldown.set(key,Date.now());setTimeout(()=>cooldown.delete(key),300000).unref()
   try{await member.send({content:'<@'+m.author.id+'> mời bạn vào kênh thoại 💜 https://discord.com/channels/'+ch.guild.id+'/'+ch.id,allowedMentions:{parse:[]}})}
   catch{return answer('Không gửi được lời mời. Bạn ấy có thể đang tắt DM.')}
   return answer('Đã gửi lời mời qua DM 📩')
 }
 let s=get()
 if(s&&(s.uid!==m.author.id||s.ch.id!==ch.id))return answer('Mình đang ở phiên thoại khác. Chỉ người gọi mình mới điều khiển phiên này.')
 if(leave){if(s)stop(s);return answer(s?'Mình đã rời kênh.':'Mình chưa vào kênh.')}
 if(extra){
   const list=s?.list,cmd=extra[1].toLowerCase(),arg=(extra[2]||'').toLowerCase()
   if(!list?.current)return answer('Hàng đợi trống. Dùng /play để thêm bài.')
   if(['queue','hàng đợi','danh sách nhạc'].includes(cmd))return answer(list.summary())
   if(['clear','xóa hàng đợi'].includes(cmd)){list.queue=[];return answer('Đã xóa các bài chờ, giữ bài đang phát.')}
   if(['skip','bỏ qua','qua bài','bài tiếp'].includes(cmd)){list.next();return answer(list.summary())}
   if(['loop','lặp'].includes(cmd)){
     const mode=/^(all|tất cả|danh sách|hàng đợi)$/.test(arg)?'all':/^(off|tắt|0)$/.test(arg)?'off':/^(one|1|một bài|bài này|bài|)$/.test(arg)?'one':null
     if(!mode)return answer('Chọn lặp một bài, cả hàng đợi hoặc tắt.')
     list.mode=mode;return answer('Chế độ lặp: '+labels[mode])
   }
   const value=cmd==='hủy hẹn giờ nhạc'?'0':arg.match(/^(\d{1,3})\s*(?:phút|p)?$/)?.[1]
   if(value==null||Number(value)>720)return answer('Nhập từ 1 đến 720 phút hoặc 0 để hủy.')
   list.timer(Number(value))
   return answer(Number(value)?'Sẽ dừng nhạc và xóa hàng đợi sau '+value+' phút.':'Đã hủy hẹn giờ nhạc.')
 }
 if(control){
   if(!s?.music)return answer('Mình chưa phát nhạc.')
   if(/^(tạm|pause)/i.test(t)){s.player.pause();return answer('Đã tạm dừng ⏸️')}
   if(/^(phát|tiếp|resume)/i.test(t)){s.player.unpause();return answer('Phát tiếp nhé 🎵')}
   endMusic(s);return answer('Đã dừng nhạc.')
 }
 if(enter){if(s)return answer('Mình đang ở trong kênh với bạn rồi.');await join(m,ch);return true}
 const owner=m.author.id===process.env.DISCORD_OWNER_ID
 const uploads=require('./uploads')
 let missing='Chưa tìm thấy bản được phép phát. Thử gõ Moonlight Sonata, Ave Maria hoặc Nocturne trong /play.'
 let job
 if(file){
   if(file.size>33554432)return answer('Tệp vượt quá 32 MB.')
   job={url:file.url,label:file.name}
   uploads.remember(m.author.id,file)
 }else if(link){
   let u
   try{u=new URL(link)}catch{return answer('Đường dẫn chưa hợp lệ.')}
   if(u.username||u.password)return answer('Hãy dùng đường dẫn không chứa thông tin đăng nhập.')
   const meta=await catalog.lookup(u)
   if(meta.direct)job={url:link,label:u.hostname}
   else if(meta.title){
     const hit=owner&&songs.pick(meta.title,meta.artist)
     job=hit?{file:hit.file,relative:hit.relative}:uploads.find(m.author.id,meta.title)||online.pick(meta.title)
   }
 }else{
   const name=play?.[1].trim()
   if(!name)return answer('Nhập tên bài sau /play bai: hoặc nhắn “phát bài …” nhé.')
   for(const term of new Set([name,name.replace(/ (?:đi|nhé|nha)$/iu,'')])){
     if(!term)continue
     const local=owner&&songs.find(term)[0]
     const recent=uploads.find(m.author.id,term)
     if(local&&(!recent||local.rank<=0))job={file:local.file,relative:local.relative}
     else job=recent||online.pick(term)
     if(job)break
   }
   if(!job){
     const [top]=await require('./youtube_metadata').search(name)
     if(top){
       const exact=top.title+' '+top.artist
       const local=owner&&songs.pick(top.title,top.artist)
       job=local?{file:local.file,relative:local.relative}:uploads.find(m.author.id,exact)||uploads.find(m.author.id,top.title)||online.pick(exact)
       if(!job)missing='Tìm thấy “'+top.title+'” — '+top.artist+' trên YouTube Music, nhưng chưa có bản được phép phát trong voice.'
     }
   }
 }
 if(!job)return answer(missing)
 if(!s){await join(m,ch);s=get()}
 if(s&&s.uid===m.author.id&&s.ch.id===ch.id&&s.conn.state.status===V.VoiceConnectionStatus.Ready)await startMusic(s,job,m)
 return true
}
module.exports={handle,endMusic,startMusic}

