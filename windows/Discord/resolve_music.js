const yt=require('./youtube_metadata')
const catalog=require('./catalog')
const songs=require('./songs')
const uploads=require('./uploads')
const online=require('./open_music')

async function soundcloud(query){
 const token=process.env.SOUNDCLOUD_ACCESS_TOKEN
 if(!token)return []
 const url=new URL('https://api.soundcloud.com/tracks')
 url.search=new URLSearchParams({q:query.slice(0,180),limit:'5',linked_partitioning:'true'})
 const response=await fetch(url,{headers:{Authorization:'OAuth '+token},redirect:'error',signal:AbortSignal.timeout(5000)})
 if(!response.ok)throw new Error('SoundCloud '+response.status)
 const data=await response.json()
 return (data.collection||data).filter(x=>x.title).map(x=>({
   title:x.title,artist:x.publisher_metadata?.artist||x.user?.username||'',source:'SoundCloud'
 }))
}
function match(name,artist,user){
 const local=user===process.env.DISCORD_OWNER_ID&&songs.pick(name,artist)
 if(local)return {file:local.file,relative:local.relative}
 const full=[name,artist].filter(Boolean).join(' ')
 return uploads.find(user,full)||uploads.find(user,name)||online.pick(full)||(!artist&&online.pick(name))
}
async function resolve(query,user){
 const prefix=query.match(/^(sc|yt):\s*/i)
 const provider=prefix?.[1].toLowerCase()
 const name=query.slice(prefix?.[0].length||0).trim()
 if(!name)return {error:'Nhập tên bài sau /play bai:, sc: hoặc yt: nhé.'}
 const url=name.match(/https?:\/\/[^\s<>]+/i)?.[0]
 let info
 if(url){
   let u
   try{u=new URL(url)}catch{return {error:'Đường dẫn chưa hợp lệ.'}}
   if(u.username||u.password)return {error:'Hãy dùng link không chứa thông tin đăng nhập.'}
   info=await catalog.lookup(u)
   if(info.direct&&!catalog.domains.test(u.hostname))return {job:{url,label:u.hostname}}
   if(!info.title)return {error:'Không đọc được tên bài từ link này. Thử nhập tên bài và nghệ sĩ.'}
   const job=match(info.title,info.artist,user)||match(info.title,'',user)
   if(job)return {job}
 }else{
   for(const term of new Set([name,name.replace(/ (?:đi|nhé|nha)$/iu,'')])){
     if(!term)continue
     const local=user===process.env.DISCORD_OWNER_ID&&songs.find(term)[0]
     const recent=uploads.find(user,term)
     const job=local&&(!recent||local.rank<=0)?{file:local.file,relative:local.relative}:recent||online.pick(term)
     if(job)return {job}
   }
 }
 const search=info?[info.title,info.artist].filter(Boolean).join(' '):name
 const providers=provider?[provider]:['sc','yt']
 let first=info,scError
 for(const source of providers){
   if(source==='sc'&&!process.env.SOUNDCLOUD_ACCESS_TOKEN){
     scError='Chưa cấu hình API SoundCloud. Thử /play bai: yt: '+search.slice(0,160)
     continue
   }
   let rows
   try{rows=source==='sc'?await soundcloud(search):await yt.search(search)}
   catch{if(source==='sc')scError='Không kết nối được API SoundCloud.';continue}
   const top=rows[0]
   if(!top)continue
   first??={...top,source:source==='sc'?'SoundCloud':'YouTube Music'}
   const job=match(top.title,top.artist,user)
   if(job)return {job}
 }
 if(first)return {error:'Tìm thấy “'+first.title+'”'+(first.artist?' — '+first.artist:'')+(first.source?' trên '+first.source:'')+', nhưng chưa có bản được phép phát trong voice.'}
 return {error:provider==='sc'&&scError||'Chưa tìm thấy bản được phép phát. Thử Moonlight Sonata, Ave Maria hoặc Nocturne.'}
}
module.exports={resolve}
