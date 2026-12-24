const V=require('@discordjs/voice')
const {spawn}=require('node:child_process')
const fs=require('node:fs')
const ext=/\.(mp3|wav|flac|ogg|opus|m4a)$/i
const cooldown=new Map()
function channel(m,client){
 if(m.guild)return m.member?.voice?.channel
 const found=[...client.guilds.cache.values()].map(g=>g.voiceStates.cache.get(m.author.id)?.channel).filter(Boolean)
 return found.length===1?found[0]:null
}
function endMusic(s){
 if(!s?.music)return
 const old=s.music;s.music=null
 old.kill();s.player.stop(true)
}
function startMusic(s,job,m){
 endMusic(s)
 const p=spawn('.venv/Scripts/python.exe',['-X','utf8','music.py'],{windowsHide:true,timeout:1300000})
 s.music=p
 const notify=t=>m.reply(t).catch(()=>{})
 const failed=()=>{if(s.music===p){endMusic(s);notify('Không đọc được bài này. Gửi file MP3, WAV, OGG, FLAC, M4A hoặc link âm thanh trực tiếp tối đa 32 MB nhé.')}}
 p.on('error',failed);p.stdin.on('error',failed);p.stderr.resume()
 p.on('close',code=>{if(code!==0||!started)failed()})
 let started=false
 p.stdout.once('readable',()=>{
   if(s.music!==p||!p.stdout.readableLength)return failed()
   try{
     const track=V.createAudioResource(p.stdout,{inputType:V.StreamType.Raw,inlineVolume:true})
     track.volume.setVolume(0.45)
     started=true
     s.player.play(track)
     s.player.once(V.AudioPlayerStatus.Idle,()=>{if(s.music===p){s.music=null;p.kill()}})
     notify('🎵 Đang phát '+(job.file||job.label||'nhạc trong kênh thoại')+'. Nhắn “dừng nhạc” để tắt.')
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
 if(!music&&!enter&&!leave&&!control&&!(invite&&target))return false
 if(music&&link){
   let u
   try{u=new URL(link)}catch{return answer('Đường dẫn chưa hợp lệ.')}
   if(/(^|\.)(youtube\.com|youtu\.be|spotify\.com)$/i.test(u.hostname)&&!u.username&&!u.password){
     await button(m,u.href,'Mở bài nhạc','Link này mở trên YouTube hoặc Spotify. Để phát trong voice, gửi file hoặc link âm thanh trực tiếp nhé.')
     return true
   }
 }
 const ch=channel(m,client)
 if(!ch)return answer('Bạn vào một kênh thoại trong server có Cecilia trước nhé. Nếu đang ở nhiều server, hãy gọi mình tại server đó.')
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
 if(control){
   if(!s?.music)return answer('Mình chưa phát nhạc.')
   if(/^(tạm|pause)/i.test(t)){s.player.pause();return answer('Đã tạm dừng ⏸️')}
   if(/^(phát|tiếp|resume)/i.test(t)){s.player.unpause();return answer('Phát tiếp nhé 🎵')}
   endMusic(s);return answer('Đã dừng nhạc.')
 }
 if(enter){if(s)return answer('Mình đang ở trong kênh với bạn rồi.');await join(m,ch);return true}
 let job
 if(file||link)job={url:file?.url||link,label:file?.name}
 else{
   if(m.author.id!==process.env.DISCORD_OWNER_ID)return answer('Bạn gửi kèm file hoặc link âm thanh nhé.')
   const files=fs.readdirSync('Music',{withFileTypes:true}).filter(f=>f.isFile()&&ext.test(f.name)).map(f=>f.name)
   const name=play[1].replace(/^(?:đi|nhé|nha)$/i,'').toLowerCase()
   const match=files.find(f=>f.toLowerCase().includes(name))
   if(!match)return answer('Chưa thấy bài này trong thư mục Music. Bạn có thể gửi file kèm tin “phát nhạc”.')
   job={file:match}
 }
 if(!s){await join(m,ch);s=get()}
 if(s&&s.uid===m.author.id&&s.ch.id===ch.id&&s.conn.state.status===V.VoiceConnectionStatus.Ready)startMusic(s,job,m)
 return true
}
module.exports={handle,endMusic,startMusic}
