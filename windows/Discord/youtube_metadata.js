const {spawn}=require('node:child_process')
const cache=new Map()
function search(text){
 const query=text.trim().slice(0,180)
 if(process.env.CECILIA_COMMANDS_ONLY==='1'||!query||/https?:\/\//i.test(query)||process.env.CECILIA_TEST_OFFLINE==='1')return Promise.resolve([])
 const key=query.toLowerCase()
 const current=cache.get(key)
 if(current?.until>Date.now())return current.rows
 const rows=new Promise(resolve=>{
   const p=spawn((process.platform==='win32'?'.venv/Scripts/python.exe':'python3'),['-X','utf8','yt_search.py'],{windowsHide:true,timeout:7000})
   let data=''
   p.stderr.resume()
   p.stdout.on('data',b=>{data+=b})
   p.on('error',()=>resolve([]))
   p.stdin.on('error',()=>resolve([]))
   p.on('close',code=>{
     try{
       const list=code===0?JSON.parse(data):[]
       resolve(list.filter(x=>x.title&&x.artist&&/^[\w-]{11}$/.test(x.videoId)))
     }catch{resolve([])}
   })
   p.stdin.end(JSON.stringify({query}))
 })
 if(cache.size>=100)cache.delete(cache.keys().next().value)
 cache.set(key,{until:Date.now()+600000,rows})
 rows.then(list=>{if(!list.length)cache.delete(key)})
 return rows
}
module.exports={search}
