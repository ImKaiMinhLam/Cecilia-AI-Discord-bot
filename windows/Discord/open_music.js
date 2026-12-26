const tracks=require('./open-music.json')
const norm=s=>s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'').replace(/đ/g,'d').replace(/[^\p{L}\p{N}]+/gu,' ').trim()
const index=tracks.map(({title,aliases},id)=>{
 const key=norm(title)
 return {id,title,key,words:new Set((key+' '+norm(aliases)).split(' '))}
})
function search(query){
 const q=norm(query)
 if(!q&&query.trim())return []
 const terms=q.split(' ').filter(Boolean)
 return index.filter(t=>terms.every(w=>t.words.has(w)||w.length>=3&&[...t.words].some(x=>x.startsWith(w))))
 .sort((a,b)=>score(a)-score(b)||a.id-b.id)
 function score(t){
   if(t.key===q)return -1
   return (t.key.includes(q)?0:500)+t.key.length
 }
}
function pick(query){
 if(!norm(query))return null
 const hit=search(query)[0]
 return hit?{openId:hit.id,label:hit.title}:null
}
module.exports={search,pick}
