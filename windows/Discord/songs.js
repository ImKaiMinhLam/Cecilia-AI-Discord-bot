const fs=require('node:fs'),path=require('node:path')
const ext=/\.(mp3|wav|flac|ogg|opus|m4a)$/i
const norm=s=>s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'').replace(/đ/g,'d').replace(/[^\p{L}\p{N}]+/gu,' ').trim()
const config=path.join(process.env.APPDATA||'.','CeciliaMyDay','music-folder.json')
let index={expires:0}
function linked(){
 try{
   const root=JSON.parse(fs.readFileSync(config,'utf8'))
   if(index.root===root&&Date.now()<index.expires)return index.files
   const files=[],todo=['']
   let visited=0
   while(todo.length&&visited++<1000&&files.length<10000){
     const sub=todo.pop()
     let entries
     try{entries=fs.readdirSync(path.join(root,sub),{withFileTypes:true})}catch{continue}
     for(const e of entries){
       const relative=path.join(sub,e.name)
       if(e.isDirectory()&&!e.name.startsWith('.'))todo.push(relative)
       else if(e.isFile()&&ext.test(e.name))files.push({name:e.name,relative})
     }
   }
   index={root,files,expires:Date.now()+15000}
   return files
 }catch{return []}
}
function find(query,dir){
 const useLinked=!dir
 dir=dir||path.join(__dirname,'Music')
 const q=norm(query.replace(ext,''))
 if(query.trim()&&!q)return []

 const results=[]
 const local=fs.existsSync(dir)?fs.readdirSync(dir,{withFileTypes:true}).filter(f=>f.isFile()&&ext.test(f.name)):[]
 for(const f of useLinked?local.concat(linked()):local){
   const name=f.name.replace(ext,''),key=norm(name)
   if(!q||q.split(' ').every(word=>key.includes(word))){
     const rank=f.name===query?-1:key===q?0:key.startsWith(q)?1:key.includes(q)?2:3
     results.push({file:f.name,name,rank,relative:f.relative})
   }
 }
 return results.sort((a,b)=>a.rank-b.rank||a.name.localeCompare(b.name,'vi'))
}
async function suggest(i){
 if(i.commandName!=='play')return i.respond([])
 const q=i.options.getFocused()
 const remote=require('./open_music').search(q).filter(t=>t.title.length<=100)
 let local=[]
 if(i.user.id===process.env.DISCORD_OWNER_ID){
   try{local=find(q).filter(x=>x.file.length<=100).slice(0,12)}catch{}
 }
 const options=local.map(x=>({name:x.file,value:x.file}))
 for(const t of remote){
   if(options.length>=25)break
   options.push({name:('♫ '+t.title).slice(0,100),value:t.title})
 }
 return i.respond(options)
}
module.exports={find,suggest}

function pick(title,artist){
 const clean=title.replace(/\s*[(\[](?:official|lyrics?|audio|video|mv|music video)[^\])]*[\])]/gi,'').trim()
 const parts=clean.split(/\s+[-–—|]\s+/)
 for(const part of [artist&&clean+' '+artist,clean,...parts.slice(1)]){
   if(!part||!norm(part)||norm(part)===norm(artist||""))continue
   const hits=find(part)
   if(hits.length===1||(hits.length>1&&hits[0].rank<hits[1].rank))return hits[0]
 }
}
module.exports.pick=pick

