const uploads=new Map()
const normalize=s=>s.replace(/\.(mp3|wav|flac|ogg|opus|m4a)$/i,'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/đ/g,'d').replace(/[^\p{L}\p{N}]+/gu,' ').trim()
function prune(){
 for(const [key,item] of uploads)if(item.until<=Date.now())uploads.delete(key)
}
function remember(user,file){
 if(!user||!file?.name||file.size>33554432)return
 const url=new URL(file.url)
 if(url.protocol!=='https:'||!['cdn.discordapp.com','media.discordapp.net'].includes(url.hostname))return
 const expiry=parseInt(url.searchParams.get('ex'),16)*1000
 const until=Math.min(expiry||Infinity,Date.now()+3600000)
 const key=user+':'+normalize(file.name)
 prune()
 uploads.delete(key)
 uploads.set(key,{user,name:file.name,url:file.url,until})
 if(uploads.size>500)uploads.delete(uploads.keys().next().value)
}
function find(user,query){
 prune()
 const q=normalize(query)
 if(!q)return null
 const matches=[...uploads.values()].reverse().filter(x=>x.user===user&&q.split(' ').every(word=>normalize(x.name).includes(word)))
 const hit=matches.find(x=>normalize(x.name)===q)||matches[0]
 return hit?{url:hit.url,label:hit.name}:null
}
module.exports={remember,find}
