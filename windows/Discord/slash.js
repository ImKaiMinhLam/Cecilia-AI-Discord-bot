const {SlashCommandBuilder,MessageFlags,Collection}=require('discord.js')
const calls=require('./calls'),myday=require('./myday')
const cmd=(name,desc)=>new SlashCommandBuilder().setName(name).setDescription(desc).setContexts(0,1)
const str=(b,name,desc,required=false,max=200)=>b.addStringOption(o=>o.setName(name).setDescription(desc).setRequired(required).setMinLength(1).setMaxLength(max))
const num=(b,name,desc,min,max,required=false)=>b.addIntegerOption(o=>o.setName(name).setDescription(desc).setRequired(required).setMinValue(min).setMaxValue(max))
const task=b=>str(b,'ten','Tên công việc',true)
const old=b=>str(b,'ngay_cu','Ngày hiện tại của việc nếu trùng tên')
const date=(b,r=false)=>str(b,'ngay','Hôm nay, mai hoặc DD/MM/YYYY',r)
const time=(b,r=false)=>str(b,'gio','Giờ bắt đầu, ví dụ 9h hoặc 14:30',r)
const duration=b=>num(b,'phut','Thời lượng tính bằng phút',1,960)
const alarm=(b,r=false)=>num(b,'nhac','Nhắc trước bao nhiêu phút, 0 để chỉ nhắc đúng giờ',0,1440,r)
const defs=[
 str(cmd('chat','Trò chuyện với Cecilia bằng tin nhắn'),'tin_nhan','Nói gì với Cecilia nào?',true,2500).addBooleanOption(o=>o.setName('rieng').setDescription('Chỉ bạn thấy câu trả lời trong server')),
 str(cmd('ask','Hỏi Cecilia và nhận câu trả lời trực tiếp'),'cau_hoi','Bạn muốn biết gì?',true,3500).addBooleanOption(o=>o.setName('rieng').setDescription('Chỉ bạn thấy câu trả lời trong server')),
 cmd('add','Thêm vào MyDay').addSubcommand(b=>alarm(duration(time(date(task(b.setName('calendar').setDescription('Thêm một việc vào lịch chung MyDay')),true),true)))),
 num(date(cmd('calendar','Xem lịch MyDay riêng tư')),'so_ngay','Số ngày muốn xem',1,31),
 alarm(duration(time(date(str(old(task(cmd('edit','Sửa giờ, ngày, tên hoặc thời lượng công việc'))),'ten_moi','Tên mới'))))),
 old(alarm(task(cmd('remind','Đổi thời gian nhắc qua DM')),true)),
 old(task(cmd('done','Đánh dấu hoàn thành'))),
 cmd('join','Vào kênh để phát nhạc, không nghe hoặc nói'),
 cmd('leave','Rời kênh thoại'),
 str(cmd('timnhac','Tìm nhạc trên nhiều nền tảng, không cần vào voice'),'tu_khoa','Tên bài, nghệ sĩ hoặc link bài hát',true,1800),
 str(str(cmd('play','Phát ngay trong voice từ kho nhạc trực tuyến hoặc thư viện'),'bai','Tên bài, link hoặc tìm theo nguồn với sc: và yt:',false,1800),'link','Liên kết bài hát hoặc âm thanh',false,1800).addAttachmentOption(o=>o.setName('file').setDescription('MP3, WAV, OGG, M4A hoặc FLAC')),
 cmd('clearqueue','Xóa các bài đang chờ, giữ bài đang phát'),
 cmd('stopmusic','Dừng nhạc, hủy hẹn giờ và xóa hàng đợi'),
 cmd('queue','Xem bài đang phát, hàng đợi, chế độ lặp và hẹn giờ'),
 cmd('skip','Bỏ qua bài đang phát'),
 cmd('clear','Xóa hàng đợi và giữ bài đang phát'),
 cmd('loop','Chế độ lặp nhạc').addStringOption(o=>o.setName('che_do').setDescription('Chọn chế độ').setRequired(true).addChoices({name:'Một bài',value:'one'},{name:'Cả hàng đợi',value:'all'},{name:'Tắt',value:'off'})),
 num(cmd('timer','Hẹn giờ dừng nhạc'),'phut','Số phút từ 1 đến 720, nhập 0 để hủy',0,720,true),
 cmd('pause','Tạm dừng nhạc'),cmd('resume','Phát tiếp'),cmd('stop','Dừng nhạc'),
 cmd('invite','Mời Cecilia hoặc bạn bè').addSubcommand(b=>b.setName('bot').setDescription('Lấy link mời Cecilia vào server')).addSubcommand(b=>b.setName('friend').setDescription('Mời một người trong server vào kênh thoại').addUserOption(o=>o.setName('ban').setDescription('Người nhận DM mời').setRequired(true)))
].map(d=>{
 if(d.name==='play')d.options.find(o=>o.name==='bai').setAutocomplete(true)
 return d.toJSON()
})
async function ask(question,channel="dm",userId){
 const r=await fetch('http://127.0.0.1:11434/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(180000),body:JSON.stringify({
 model:'qwen3.5:4b',think:false,stream:false,options:{num_ctx:8192,num_predict:1400,temperature:0.25},
 messages:[{role:'system',content:'Bạn là Cecilia. Trả lời đúng câu hỏi ngay từ câu đầu bằng ngôn ngữ của người hỏi. Ưu tiên chính xác, trực tiếp, ngắn gọn, đủ ý. Không chào hỏi, tự giới thiệu, đùa, thêm emoji hoặc hỏi lan man. Nếu cần, giải thích từng bước. Không bịa dữ kiện. Bạn không có truy cập web trực tiếp, lịch cá nhân hoặc khả năng thực hiện thao tác trong chế độ hỏi đáp. Không tuyên bố đã thao tác.'+require('./address')(channel,userId)},{role:'user',content:question}]
 })})
 if(!r.ok)throw Error('Ollama')
 return (await r.json()).message.content.trim()||'Mình chưa có đủ thông tin để trả lời.'
}
const chats=new Map()
async function chat(i,priv){
 const text=i.options.getString('tin_nhan',true).trim()
 if(!text)return 'Bạn nhập tin nhắn nhé.'
 const key=[i.channelId,i.user.id,!!priv].join(':')
 const now=Date.now()
 for(const [k,v] of chats)if(now-v.time>900000)chats.delete(k)
 const past=chats.get(key)?.messages||[]
 const user={role:'user',content:text}
 const prompt='Bạn là Cecilia. Trò chuyện thân thiện, dễ thương, tự nhiên, trả lời ngắn theo ngữ cảnh. Không đóng vai người dùng. Không tuyên bố đã thực hiện thao tác. Nếu được yêu cầu thay đổi lịch, hướng dẫn nhắn riêng cho Cecilia.'+require('./address')(i.inGuild()?'guild':'dm',i.user.id)
 const r=await fetch('http://127.0.0.1:11434/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(120000),body:JSON.stringify({model:'qwen3.5:4b',think:false,stream:false,options:{num_ctx:8192,num_predict:400},messages:[{role:'system',content:prompt},...past,user]})})
 if(!r.ok)throw Error('Ollama')
 const answer=(await r.json()).message.content.trim()
 if(!answer)throw Error('Empty chat')
 if(chats.size>=200)chats.delete(chats.keys().next().value)
 chats.set(key,{time:Date.now(),messages:[...past,user,{role:'assistant',content:answer}].slice(-8)})
 return answer
}
async function register(client){
 const {sync,report}=require('./sync-commands')
 try{return await sync(client.rest,client.application.id,defs,report)}
 catch(e){report('Không xác minh được danh sách lệnh • '+(e.code||e.status||'network'))}
}
async function handle(i,client,get,join,stop){
 if(i.isAutocomplete?.())return require('./songs').suggest(i)
 if(!i.isChatInputCommand()||!defs.some(d=>d.name===i.commandName))return
 const name=i.commandName,opts=i.options
 const priv=!['ask','chat'].includes(name)||!!opts.getBoolean('rieng')
 await i.deferReply(priv&&i.inGuild()?{flags:MessageFlags.Ephemeral}:{})
 let first=true
 async function reply(data){
   const payload=typeof data==='string'?{content:data}:{...data}
   payload.allowedMentions={parse:[]}
   if(first){first=false;return i.editReply(payload)}
   if(priv&&i.inGuild())payload.flags=MessageFlags.Ephemeral
   return i.followUp(payload)
 }
 async function send(text){
   while(text.length>1900){
     let n=text.lastIndexOf('\n',1900)
     if(n<900)n=1899
     if(/[\uD800-\uDBFF]/.test(text[n-1]))n--
     await reply(text.slice(0,n));text=text.slice(n).trimStart()
   }
   if(text)await reply(text)
 }
 try{
   if(name==='timnhac')return await reply(await require('./catalog').discover(opts.getString('tu_khoa',true)))
   if(name==='chat')return await send(await chat(i,priv))
   if(name==='ask'){const answer=await ask(opts.getString('cau_hoi',true),i.inGuild()?'guild':'dm',i.user.id);require('./vtube').signal(answer);await send(answer);return}
   if(['calendar','edit','remind','done','add'].includes(name)){
     const args=Object.fromEntries((name==='add'?opts.data[0].options:opts.data).map(o=>[o.name,o.value]))
     const result=await myday.command(i.user.id,name,args)
     return await send(result.reply||result.error)
   }
   const m={author:i.user,guild:i.guild,member:i.member,channel:i.channel,reply,attachments:new Collection(),mentions:{members:new Collection()}}
   let q=({clearqueue:"clear",stopmusic:"stop"})[name]||name
   if(name==='timer')q+=' '+opts.getInteger('phut',true)
   if(name==='loop')q+=' '+opts.getString('che_do',true)
   if(name==='invite'){
      if(opts.getSubcommand()==='bot')q='invite bot'
      else{
        if(!i.guild)return await reply('Dùng /invite friend trong server của bạn nhé.')
        const friend=opts.getUser('ban',true)
        m.mentions.members.set(friend.id,opts.getMember('ban')||await i.guild.members.fetch(friend.id))
        q='mời <@'+friend.id+'> vào call'
      }
   }
   if(name==='play'){
      const file=opts.getAttachment('file'),link=opts.getString('link'),title=opts.getString('bai')
      if([file,link,title].filter(Boolean).length>1)return await reply('Chọn một nguồn nhạc mỗi lần nhé.')
      if(file&&!/\.(mp3|wav|ogg|opus|m4a|flac)$/i.test(file.name))return await reply('Định dạng file chưa được hỗ trợ.')
      if(file)m.attachments.set(file.id,file)
      q='play '+(link||title||'')
   }
   await calls.handle(m,q,client,get,join,stop)
 }catch(e){await reply(['ask','chat'].includes(name)?'Không nhận được câu trả lời. Kiểm tra Ollama và qwen3.5:4b.':'Chưa thực hiện được. Kiểm tra kết nối và quyền của bot.')}
}
module.exports={defs,handle,register,ask}





