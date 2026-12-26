const fs=require('node:fs'),path=require('node:path')
const ext=/\.(mp3|wav|flac|ogg|opus|m4a)$/i
const norm=s=>s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'').replace(/đ/g,'d').replace(/[^\p{L}\p{N}]+/gu,' ').trim()
function find(query,dir=path.join(__dirname,'Music')){
 const q=norm(query.replace(ext,''))
 if(query.trim()&&!q)return []
 if(!fs.existsSync(dir))return []
 const results=[]
 for(const f of fs.readdirSync(dir,{withFileTypes:true})){
   if(!f.isFile()||!ext.test(f.name))continue
   const name=f.name.replace(ext,''),key=norm(name)
   if(!q||q.split(' ').every(word=>key.includes(word))){
     const rank=f.name===query?-1:key===q?0:key.startsWith(q)?1:key.includes(q)?2:3
     results.push({file:f.name,name,rank})
   }
 }
 return results.sort((a,b)=>a.rank-b.rank||a.name.localeCompare(b.name,'vi'))
}
async function suggest(i){
 if(i.commandName!=='play'||i.user.id!==process.env.DISCORD_OWNER_ID)return i.respond([])
 let matches=[]
 try{matches=find(i.options.getFocused())}catch{}
 return i.respond(matches.filter(x=>x.file.length<=100).slice(0,25).map(x=>({name:x.file,value:x.file})))
}
module.exports={find,suggest}
async function fromLink(link){
 const url=new URL(link)
 const spotify=url.hostname==='open.spotify.com'
 const endpoint=spotify?'https://open.spotify.com/oembed':'https://www.youtube.com/oembed'
 if(spotify&&!/^\/(?:intl-[a-z]+\/)?track\//i.test(url.pathname))return null
 if(!spotify&&!/^(?:(?:www|m|music)\.)?(youtube\.com|youtu\.be)$/i.test(url.hostname))return null
 url.protocol='https:';url.hash=''
 for(const key of [...url.searchParams.keys()])if(key!=='v')url.searchParams.delete(key)
 const res=await fetch(endpoint+'?format=json&url='+encodeURIComponent(url.href),{signal:AbortSignal.timeout(5000),redirect:'error'})
 if(!res.ok)return null
 const title=(await res.json()).title?.trim()
 if(!title)return null
 const clean=title.replace(/\s*[(\[](?:official|lyrics?|audio|video|mv|music video)[^\])]*[\])]/gi,'').trim()
 for(const part of [title,clean,...clean.split(/\s+[-–—|]\s+/).slice(1)]){
   if(!norm(part))continue
   const hits=find(part)
   if(hits.length===1||(hits.length>1&&hits[0].rank<hits[1].rank))return hits[0].file
 }
 return null
}
module.exports.fromLink=fromLink
