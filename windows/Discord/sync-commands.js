const {Routes}=require('discord.js')
const fs=require('node:fs')
function shape(c,root=false){
 const result={name:c.name,type:c.type??1,description:c.description,options:(c.options||[]).map(o=>shape(o))}
 if(root){result.contexts=[...(c.contexts||[])].sort();result.installs=[...(c.integration_types||[0])].sort()}
 else{
   result.autocomplete=!!c.autocomplete;result.required=!!c.required
   for(const field of ['min_length','max_length','min_value','max_value'])if(c[field]!=null)result[field]=c[field]
 }
 return JSON.stringify(result)
}
async function sync(rest,id,defs,report){
 const route=Routes.applicationCommands(id)
 const app=await rest.get(Routes.currentApplication())
 const types=Object.keys(app.integration_types_config||{}).map(Number).filter(x=>x===0||x===1)
 if(!types.length)types.push(0)
 defs=defs.map(d=>({...d,contexts:[0,1],integration_types:types}))
 const existing=await rest.get(route)
 const errors=[]
 for(const d of defs){
   if(existing.some(x=>shape(x,true)===shape(d,true)))continue
   try{await rest.post(route,{body:d})}
   catch(e){errors.push(d.name+' ('+(e.code||e.status||'network')+')')}
 }
 const retired=c=>c.type===1&&['clearqueue','stopmusic'].includes(c.name)&&!defs.some(d=>d.name===c.name)
 for(const old of existing.filter(retired)){
   try{await rest.delete(Routes.applicationCommand(id,old.id))}
   catch(e){errors.push(old.name+' ('+(e.code||e.status||'network')+')')}
 }
 const after=await rest.get(route)
 const stale=after.filter(retired).map(c=>'/'+c.name)
 const missing=defs.filter(d=>!after.some(c=>shape(c,true)===shape(d,true))).map(d=>'/'+d.name)
 const status=(defs.length-missing.length)+'/'+defs.length+(missing.length?' • Chưa khớp '+missing.join(', ')+' '+errors.join(', '):' • Discord đã xác nhận lệnh server và DM')+(stale.length?' • Chưa xóa được '+stale.join(', '):'')
 report(status+(types.includes(1)?' • Có User Install':' • Dùng server chung'))
 return status
}
function report(status){
 console.log('Lệnh Discord: '+status)
 try{fs.writeFileSync('command-status.txt',new Date().toISOString()+' '+status,'utf8')}catch{}
}
module.exports={sync,report}


