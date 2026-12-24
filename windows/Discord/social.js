const emoji=/\p{Extended_Pictographic}(?:\uFE0F|\p{Emoji_Modifier})?(?:\u200D\p{Extended_Pictographic}(?:\uFE0F|\p{Emoji_Modifier})?)*/u
const moods=[
 [/buồn|khóc|mệt|đau|chia tay|sad|cry/i,'🫂','hug|om|sad|cry|comfort'],
 [/chúc mừng|sinh nhật|thắng|birthday|congrats/i,'🎉','party|birthday|yay|congrat'],
 [/yêu|thương|cảm ơn|love|thank/i,'💜','heart|love|thank|tim'],
 [/haha|hihi|cười|lol/i,'😂','laugh|haha|lol'],
 [/xin chào|chào bạn|^chào|^(hi|hello|hey)\b/i,'👋','wave|hello|chao|hey'],
 [/ngủ ngon|good night/i,'🌙','night|sleep|ngu']
]
function fold(t){return t.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().trim()}
function mood(t){return moods.find(([pattern])=>pattern.test(t))||[null,'😊',null]}
function decorate(text,q){
 const out=text.trim()||'Mình đây!'
 return emoji.test(out)||/<a?:\w+:\d+>/.test(out)?out:out+' '+mood(q)[1]
}
async function react(m,q){
 const cmd=q.match(/^react(?:\s+(.+))?$/i)
 try{
 const target=cmd&&m.reference?.messageId?await m.fetchReference():m
 const arg=cmd?.[1]||''
 const custom=arg.match(/^<a?:\w+:(\d+)>$/)
 const icon=custom?m.guild?.emojis.cache.get(custom[1]):arg.match(emoji)?.[0]||mood(arg||q)[1]
 if(!icon)throw Error('Emoji')
 await target.react(icon)
 }catch(e){
 if(cmd)await m.reply('Mình chưa thả được reaction. Kiểm tra quyền Add Reactions, Read Message History và emoji của server nhé 🙏')
 }
 return !!cmd
}
async function stickers(m){
 const all=await m.guild.stickers.fetch().catch(()=>m.guild.stickers.cache)
 return [...all.values()].filter(s=>s.available!==false)
}
async function stickerCommand(m,q){
 const cmd=q.match(/^(?:gửi\s+)?sticker(?:\s+(.+))?$/i)
 if(!cmd)return false
 if(!m.guild){await m.reply('Sticker của server chỉ gửi trong server nhé 💜');return true}
 const list=await stickers(m)
 const key=fold(cmd[1]||'')
 if(!list.length)await m.reply('Mình chưa thấy sticker khả dụng trong server này 🥺')
 else if(['list','danh sach'].includes(key))await m.reply(('Sticker của server ✨ '+list.map(s=>s.name).join(' • ')).slice(0,1950))
 else{
 const s=key?(list.find(s=>fold(s.name)===key)||list.find(s=>fold(s.name).includes(key))):list[Math.floor(Math.random()*list.length)]
 if(!s)await m.reply('Không tìm thấy sticker đó. Gõ sticker list kèm tên mình để xem danh sách 🔎')
 else await m.reply({content:'Gửi bạn nè 💜',stickers:[s.id]}).catch(()=>m.reply('Mình chưa gửi được sticker này. Thử sticker khác trong server nhé 🙏'))
 }
 return true
}
async function reply(m,text,q){
 const content=decorate(text.slice(0,1980),q)
 const pattern=mood(q)[2]
 if(m.guild&&pattern&&q.length<80){
 const match=[...m.guild.stickers.cache.values()].find(s=>s.available!==false&&new RegExp('(^|[^a-z])('+pattern+')([^a-z]|$)').test(fold(s.name)))
 if(match){
 try{return await m.reply({content,stickers:[match.id]})}
 catch(e){if(![400,403,404].includes(e.status))throw e}
 }
 }
 return m.reply(content)
}
module.exports={react,stickerCommand,reply}

